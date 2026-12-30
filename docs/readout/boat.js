// The same seat model drives the drawing and the fare. The far rail is
// painted before the deck fittings, and the near rail after them.
(() => {
  const fleet = document.querySelector('#fleet');
  const ink = '#472d24', red = '#ad4023', paper = '#fffaf0', shade = '#dbccba';
  const point = (x,y,z) => [+(x + y * .91).toFixed(2), +(-x * .405 + y * .55 - z).toFixed(2)];
  const path = (points, fill, stroke=ink, width=1) =>
    '<path d="M' + points.map(p=>point(...p)).join('L') + (fill==='none'?'':'Z') +
      '" fill="'+fill+'" stroke="'+stroke+'" stroke-width="'+width+'"/>';
  const line = (points, color=ink, width=1) => path(points,'none',color,width);
  function block(x,y,z,w,d,h,top=paper,side=shade,end='#b6a593',edge=ink,width=.8) {
    const a=x+w, b=y+d, t=z+h;
    return path([[x,y,z],[x,b,z],[x,b,t],[x,y,t]],end,edge,width)
      + path([[x,b,z],[a,b,z],[a,b,t],[x,b,t]],side,edge,width)
      + path([[x,y,t],[x,b,t],[a,b,t],[a,y,t]],top,edge,width);
  }

  function boat() {
    const hull = [[-211,-51],[-203,-60],[135,-60],[171,-54],[205,-36],[240,0],[212,32],[170,54],[135,60],[-203,60],[-211,51]];
    const rim = (s,z) => hull.map(([x,y])=>[x*s,y*s,z]);
    function strake(lo,hi,a,b,colors) {
      const upper=rim(b,hi), lower=rim(a,lo);
      return [10,9,8,7,6,5].map((j,i)=>{
        const k=(j+1)%hull.length;
        return path([lower[j],lower[k],upper[k],upper[j]],colors[i],colors[i],.65);
      }).join('');
    }
    let art = path(rim(.99,-36),'#684e40','none');
    art += strake(-35,-25,.938,.973,['#4b2e23','#563522','#782d1c','#842d1c','#9d3922','#a13d25']);
    art += strake(-25,-11,.973,.99,['#92402e','#8b3824',red,'#b0472d','#c75132','#cd5834']);
    art += strake(-11,0,.99,1,['#b3a28e','#cfbda8','#ecdccb','#f1e8d9','#faf0dc',paper]);
    art += path(rim(1,0),paper,ink,1.7)+path(rim(.964,0),'#e9deca','#96795e',.9);
    for(let y=-48;y<=48;y+=8) art+=line([[-198,y,1],[174-Math.abs(y)*.45,y,1]],'#cabba3',.65);

    function rail(edge) {
      let s='';
      const posts=edge.map(([x,y])=>[x,y,14]);
      for(const [x,y] of edge) s+=line([[x,y,0],[x,y,14]],ink,1.35);
      return s+line(posts,ink,1.65)+line(posts.map(([x,y])=>[x,y,7]),'#84695a',1);
    }
    const far=Array.from({length:12},(_,i)=>[-196+i*30,-55]);
    art+=rail([...far,[167,-49],[201,-32],[230,0]]);
    // Wheelhouse, windows, visor, mast and running lights.
    art+=block(106,-39,1,53,78,34);
    art+=block(103,-41,34,58,82,4,'#efe5d6',red,'#842d22');
    art+=block(111,-35,38,43,70,25,paper,'#e4dac9','#ccc1b3');
    for(let i=0;i<4;i++) art+=block(110,-32+i*16.5,42,2,14,17,'#bdcbcb','#bac5c2','#484e50');
    for(let i=0;i<3;i++) art+=block(113+13*i,34,42,11,2,17,shade,'#504943','#b19d88');
    for(let i=0;i<3;i++) art+=line([[114+i*13,36,44],[119+i*13,36,56]],'#b2b5ac',1.5);
    art+=block(106,-40,63,53,80,4,paper,red,red);
    art+=block(124,-6,67,11,12,6);
    art+=line([[129,0,73],[129,0,111]],ink,2.3)+line([[129,-11,89],[129,11,89]],ink,1.7);
    art+=path([[129,0,110],[97,0,115],[129,0,96]],red,red);
    art+=block(110,31,67,5,6,4,red,red,ink);
    for(const y of [-36,28]) art+=block(164,y,1,8,8,9,shade,ink,ink);
    art+=block(180,-9,1,19,18,5,paper,shade,shade);
    // Four rows of ten seats with a centre aisle. Each base and backrest
    // inherit a single occupied state so the rows count correctly.
    for(let row=0;row<4;row++) {
      const y=[-46,-27,9,28][row];
      for(let col=9;col>=0;col--) {
        const x=-163+col*26;
        art+='<g class="seat" data-seat="'+(row*10+col)+'">' +
          block(x+3,y+3,1,10,11,6,shade,'#856955',ink) +
          block(x,y,7,17,16,4,'var(--cushion)','var(--trim)','var(--trim)',ink,.65) +
          block(x-1,y,10,4,16,11,'var(--cushion)','var(--trim)','var(--cushion)',ink,.7) +
          line([[x-1,y+1,18],[x-1,y+15,18]],'#fff4dd',.75) + '</g>';
      }
    }
    art+=rail([[-205,-46],[-205,-20],[-205,19],[-205,46]]);
    art+=rail([...far.map(([x])=>[x,55]),[167,49],[202,30],[230,0]]);
    for(const x of [-173,-65,43,145]) {
      art+=line([[x,56,10],[x,61,-15]],ink,6);
      art+=line([[x-1,57,9],[x-1,62,-13]],'#8a7468',1.3);
    }
    for(const x of [-121,92]) {
      const [a,b]=point(x,59,3);
      art+='<g transform="matrix(1 -.405 0 1 '+a+' '+b+')"><circle r="9" fill="none" stroke="'+red+'" stroke-width="5"/><circle r="9" fill="none" stroke="'+paper+'" stroke-width="5" stroke-dasharray="5 9.137"/></g>';
    }
    return art;
  }
  const parts = boat();
  const vessels = [0,1].map(index=>{
    const group=document.createElementNS('http://www.w3.org/2000/svg','g');
    group.innerHTML=parts;
    return {group, seats:[...group.querySelectorAll('.seat')]};
  });
  let scale=0, filled=-1;
  window.sail = (count, t, dt, still) => {
    const target=Number(count>40);
    scale=still ? target : scale+(target-scale)*(1-Math.exp(-dt*5.8));
    if(Math.abs(target-scale)<.001) scale=target;
    for(const [i,{group,seats}] of vessels.entries()) {
      if(count!==filled) {
        for(const seat of seats) seat.classList.toggle('aboard', Number(seat.dataset.seat)<count-40*i);
      }
      const size=.98-.285*scale;
      const x = i ? 550-124*scale : 314-107*scale;
      const y = (i ? 290 : 194-51*scale) + (still ? 0 : Math.sin(t*2.1+i)*2.6);
      group.setAttribute('transform','translate('+x+' '+y+') scale('+size+')');
      if(i) group.style.opacity=scale;
    }
    // Keep the poster alone until the boats have seats, positions and opacity.
    if (filled === -1) fleet.append(...vessels.map(vessel => vessel.group));
    filled=count;
    return scale;
  };
})();
