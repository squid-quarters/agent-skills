// Two procedural surfaces. Text, controls and product drawings are independent of WebGL.
function surface(canvas, water) {
  const gl=canvas.getContext('webgl', {alpha:true, antialias:false, depth:false, premultipliedAlpha:false});
  if (!gl) return null;
  const program=gl.createProgram();
  function shader(type, source) {
    const shader=gl.createShader(type);
    gl.shaderSource(shader,source);
    gl.compileShader(shader);
    gl.attachShader(program,shader);
    gl.deleteShader(shader);
  }
  shader(gl.VERTEX_SHADER, 'attribute vec2 p; varying vec2 uv; void main(){uv=p*.5+.5;gl_Position=vec4(p,0.,1.);}');
  shader(gl.FRAGMENT_SHADER, `
    precision highp float;
    varying vec2 uv;
    uniform float time,level;
    float hash(vec2 v) {return fract(sin(dot(v,vec2(12.13,42.77)))*4375.23);}
    float bell(float x) {return exp(-x*x);}
    void main(){
      vec2 p = (uv-.5)*vec2(1.6,1.);
      float fade = 1.-smoothstep(.22,.515,length(vec2(p.x*.62,p.y)));
      ${water ? `
      // Narrow highlights drift at different rates across the crossing.
      vec2 q=vec2(p.x,p.y*1.54);
      float row=floor(q.y*62.);
      float drift=time*.21+hash(vec2(row,4.))*20.;
      float y=fract(q.y*62.)-.5+.11*sin(q.x*21.+drift);
      float glint=bell(y*9.)*smoothstep(.28,.86,sin(q.x*23.+drift)*.7+sin(q.x*8.-drift*2.)*.4);
      float swell=sin(q.x*7.+q.y*29.+time)+sin(q.x*5.-q.y*40.+time*.7);
      float glow=.14+.023*swell+glint*.37;
      vec2 r=q-vec2(-.267,.20)*level;
      float wake=bell((r.y-r.x*.58+.116)*8.)*bell((r.x+.04)*2.52);
      float tail=bell((r.y-r.x*.58+.145+.012*swell)*46.)*bell((r.x+.55)*5.);
      vec2 s=q-vec2(.26,-.36);
      wake+=level*bell((s.y-s.x*.58+.085)*10.)*bell(s.x*3.7);
      gl_FragColor=vec4(.135,.32,.31,fade*(glow+.26*wake+.22*tail));
      `:`
      // A bundle of ruled lines gathers into a moving sound wave.
      float x=p.x;
      float weight=.48+level*.72;
      float band=.39+.55*bell(4.*(x+.45))+.5*bell(6.*(x-.5));
      float sum=0.;
      for(int i=0;i<17;i++){
        float j=float(i)/16.-.5;
        float phase=time*1.9+j*3.4;
        float h=sin(11.*x-phase)*.105 + sin(20.*x+phase*.7+j)*.042;
        float target=weight*band*h+j*.175+.02;
        sum+=bell((p.y-target)*650.)*.35;
      }
      gl_FragColor=vec4(.19,.18,.16,min(.56,sum)*fade);
      `}
    }`);
  gl.linkProgram(program);
  if(!gl.getProgramParameter(program,gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER,gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER,new Float32Array([-1,-1,3,-1,-1,3]),gl.STATIC_DRAW);
  const p=gl.getAttribLocation(program,'p');
  gl.vertexAttribPointer(p,2,gl.FLOAT,false,0,0);
  gl.enableVertexAttribArray(p);
  const clock=gl.getUniformLocation(program,'time'), input=gl.getUniformLocation(program,'level');
  return (sec,value)=>{
    gl.viewport(0,0,canvas.width,canvas.height);
    gl.uniform1f(clock,sec);
    gl.uniform1f(input,value);
    gl.drawArrays(gl.TRIANGLES,0,3);
  };
}

(() => {
  const $=s=>document.querySelector(s);
  const water=!!$('#fleet'), art=$('.illustration'), back=$('#shader');
  if (water && !window.sail) return;
  const bird=$('#companion'), ctx=bird?.getContext('2d');
  const range=$('#guests'), audio=$('audio'), listen=$('#listen');
  const prefers=matchMedia('(prefers-reduced-motion: reduce)');
  const motion=$('#motion'), progress=$('.progress'), label=$('#caption');
  const names=water ? [
    'One boat holds 40 guests. Guest 41 doubles the fare.',
    'What if five more people come?',
    'See the trade-off. The fare doubles to $480.'
  ] : [
    'Start with an article. Pick the passages to hear.',
    'Kokoro Heart turns the edited text into audio.',
    'Follow the highlighted passage and save your place.'
  ];
  let running=!water && !prefers.matches, elapsed=0, visible=true, last=0, frame=0;
  let phase=-1, species='raspberry', t=0, showingAudio=false, easing=0, size=0;
  let shader=surface(back,water);
  const excerptEnd=8.136; // First passage boundary in the essay timeline.
  const bars=water ? [] : Array.from({length:48},(_,i)=>{
    const bar=document.createElementNS('http://www.w3.org/2000/svg','path');
    $('#score').append(bar);
    return bar;
  });
  function measure(){
    size=Math.max(1,Math.floor(Math.min(1200,art.clientWidth*devicePixelRatio)));
    back.width=size;
    back.height=Math.round(size*.625);
    if (ctx) {
      bird.width=size;
      bird.height=Math.round(size*.6);
      ctx.setTransform(bird.width/600,0,0,bird.height/360,0,0);
    }
    request();
  }
  function describe() {
    const title=running?'Pause animation':elapsed>=12?'Replay animation':'Play animation';
    motion.setAttribute('aria-label',title);
    motion.title=title;
    motion.dataset.icon=running?'pause':elapsed>=12?'replay':'play';
    motion.hidden=water && prefers.matches;
    progress.hidden=motion.hidden;
  }
  function setCount(count) {
    range.value=count;
    const boats=Math.ceil(count/40);
    $('#total').textContent=boats===1?'1 boat · $240':'2 boats · $480';
    $('#headcount').textContent=count+' guests';
    range.setAttribute('aria-valuetext',count+' guests, '+$('#total').textContent);
  }
  function request(){
    if(!frame && visible && !document.hidden) frame=requestAnimationFrame(render);
  }
  function render(now) {
    frame=0;
    const dt=Math.min(.1,(now-(last||now))/1000);
    last=now;
    const playing=audio && !audio.paused && !audio.ended;
    const still=prefers.matches;
    if(running) {
      elapsed=Math.min(12,elapsed+dt);
      if(elapsed===12) { running=false; describe(); }
    }
    if(running || playing) t+=dt;
    let level=0;
    if(!showingAudio && phase!==-2) {
      const index=Math.min(2,Math.floor(elapsed/4));
      if(index!==phase) {
        phase=index;
        art.dataset.step=phase;
        label.textContent=names[index];
      }
      progress.style.setProperty('--played',elapsed/12);
      if(range) {
        const guests=36+Math.round(5*Math.min(1,Math.max(0,(elapsed-4)/2.2)));
        if(+range.value!==guests || !range.hasAttribute('aria-valuetext')) setCount(guests);
      }
    }
    if(water) {
      level=window.sail(+range.value,t,dt,still || (!running && phase!==-2));
      $('#fleet-poster').hidden=true;
      easing=Math.max(0,easing-dt);
    } else {
      const second=showingAudio?audio.currentTime:t;
      level=window.speech?.samples[Math.floor(second*60)] || 0;
      const samples=window.speech?.samples;
      if(samples && (phase===1 || showingAudio)) bars.forEach((bar,i)=>{
        const a=samples[(Math.floor((still?0:second)*60)+i*2)%samples.length];
        const h=1+Math.sin(Math.PI*i/48)*(2+18*a*a);
        const x=i*5.25+5;
        bar.setAttribute('d','M'+x+' '+(21-h)+'v'+(h*2));
      });
      if(ctx && window.drawStride) {
        ctx.clearRect(0,0,600,360);
        window.drawStride(ctx,{bird:species,scene:'perch',t,run:1,energy:level,
          reduced:still,kick:0,jump:0,stride:t});
        bird.hidden=false;
        $('#poster').hidden=true;
      }
      if(showingAudio) {
        progress.style.setProperty('--played',Math.min(1,audio.currentTime/excerptEnd));
      }
    }
    shader?.(still?0:t,still?0:level);
    if(running || (playing && !still) || easing>0) request();
    else last=0;
  }
  motion.onclick=()=>{
    if(running) {running=false; easing=0;}
    else {
      if(showingAudio) {audio.pause();audio.currentTime=0;}
      if(phase===-2 || elapsed>=12 || showingAudio) elapsed=0;
      showingAudio=false;
      running=true;
      phase=-1;
    }
    describe(); request();
  };
  if(water) {
    $('.adjust').hidden=false;
    range.onfocus=()=>{if(running) {running=false;describe();}};
    range.oninput=()=>{
      phase=-2;
      running=false;
      elapsed=12;
      easing=prefers.matches?0:1.4;
      setCount(+range.value);
      label.textContent=+range.value>40?'The second boat takes the fare to $480.':'Everyone fits on one boat for $240.';
      progress.style.setProperty('--played',1);
      describe(); request();
    };
  } else {
    $('.switch').hidden=false;
    for (const button of document.querySelectorAll('[data-bird]')) button.onclick=()=>{
      species=button.dataset.bird;
      document.querySelector('[data-bird][aria-pressed=true]').setAttribute('aria-pressed','false');
      button.setAttribute('aria-pressed','true');
      $('#poster').src='sample/'+species+'.webp';
      if(!prefers.matches) art.animate([{opacity:.4,transform:'translateY(3px)'},{opacity:1,transform:'none'}],{duration:320,easing:'ease-out'});
      request();
    };
    let deadline;
    const error=$('#audio-status');
    function failed() {
      clearTimeout(deadline);
      showingAudio=false;
      phase=-1;
      error.textContent='The audio couldn’t play. Try again or read the transcript.';
      $('#text-link').hidden=false;
      listen.textContent='Try again';
      $('.excerpt').classList.remove('playing');
      request();
    }
    listen.hidden=false;
    listen.onclick=async()=>{
      if(!audio.paused) return audio.pause();
      error.textContent='';
      $('#text-link').hidden=true;
      running=false; showingAudio=true; phase=-1; elapsed=12;
      art.dataset.step=1;
      label.textContent='Why I Take the Long Way Home · Kokoro Heart';
      describe();
      try {
        if(audio.error) audio.load();
        await audio.play();
      } catch (e) {
        if(e.name!=='AbortError') failed();
      }
    };
    audio.onerror=failed;
    audio.onpause=()=>{
      clearTimeout(deadline);
      if(!error.textContent) listen.textContent=audio.currentTime?'Resume excerpt':'Hear 8 seconds';
      $('.excerpt').classList.remove('playing');
      request();
    };
    function stopAtBoundary() {
      clearTimeout(deadline);
      if(audio.paused || !showingAudio) return;
      const left=excerptEnd-audio.currentTime;
      if(left>0) {
        deadline=setTimeout(stopAtBoundary,Math.max(20,left*1000));
        return;
      }
      audio.pause();
      audio.currentTime=0;
      showingAudio=false;
      phase=-1;
      request();
    }
    audio.ontimeupdate=stopAtBoundary;
    audio.onplaying=()=>{
      listen.textContent='Pause excerpt';
      $('.excerpt').classList.add('playing');
      stopAtBoundary();
      request();
    };
  }
  function suspend(){ cancelAnimationFrame(frame); frame=last=0; }
  document.addEventListener('visibilitychange',()=>document.hidden?suspend():request());
  new IntersectionObserver(([entry])=>{visible=entry.isIntersecting;visible?request():suspend()}).observe($('.explain'));
  prefers.addEventListener('change',()=>{
    running=false;
    if (water && prefers.matches && phase!==-2) {
      elapsed=0;
      phase=-1;
    }
    describe(); request();
  });
  back.addEventListener('webglcontextlost',e=>{e.preventDefault();shader=null;});
  back.addEventListener('webglcontextrestored',()=>{shader=surface(back,water);request()});
  new ResizeObserver(measure).observe(art);
  measure(); describe();
})();
