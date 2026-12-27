import{Bn as V,C as e,Dn as t,R as ae,Vn as i,X as a,Z as o,a as s,at as c,it as l,ln as u,o as d,sn as f,yn as p}from"./three.core-nH_VkGms.js";var m,h;function g(e,t){let n=m.createBuffer(2,m.sampleRate*e,m.sampleRate);for(let e=0;e<2;e++){let r=n.getChannelData(e),i=0;for(let e=0;e<r.length;e++){let n=Math.random()*2-1;r[e]=t?(i=(i+.02*n)/1.02)*3.5:n}let a=Math.floor(m.sampleRate*.2);for(let e=0;e<a;e++)r[e]=r[e]*Math.sqrt(e/a)+r[r.length-a+e]*Math.sqrt(1-e/a)}return n}function _(...e){return e.reduce((e,t)=>(e.connect(t),t)),e[0]}var v=(e,t,n=.5)=>Object.assign(new BiquadFilterNode(m,{type:e,frequency:t,Q:n})),y=e=>new GainNode(m,{gain:e});function b(e,t){let n=m.createBuffer(1,8e3*e,8e3),r=n.getChannelData(0),i=e*t,a=Float32Array.from({length:i},()=>Math.random()**1.5);for(let e=0;e<r.length;e++){let t=e/r.length*i,n=Math.floor(t),o=(1-Math.cos((t-n)*Math.PI))/2;r[e]=a[n]*(1-o)+a[(n+1)%i]*o}return n}function x(){let e=m.createBuffer(2,m.sampleRate*.6,m.sampleRate);for(let t=0;t<2;t++){let n=e.getChannelData(t),r=0;for(let e=0;e<n.length;e++){let t=e/m.sampleRate;r+=(Math.random()*2-1-r)*(.12+.4*Math.exp(-t*14)),n[e]=t<.006?0:r*Math.exp(-t*11)*Math.min(1,(.6-t)*20)}}return e}var ee={},S=()=>ee.white??=g(9),C=()=>ee.brown??=g(11,!0),w=e=>{let t=new AudioBufferSourceNode(m,{buffer:e,loop:!0});return t.start(),t},te={rain(e){_(w(S()),v(`highpass`,350),v(`lowpass`,2600),y(.045),e),_(w(function(){let e=m.createBuffer(2,m.sampleRate*7,m.sampleRate);for(let t=0;t<260;t++){let t=Math.floor(Math.random()*(e.length-4e3)),n=900+Math.random()*2600,r=.03+Math.random()**4*.35,i=Math.random();for(let a=0;a<2;a++){let o=e.getChannelData(a),s=r*Math.sqrt(a?i:1-i);for(let e=0;e<2200;e++)o[t+e]+=s*Math.exp(-e/190)*(Math.sin(e*n*6.283/m.sampleRate)*.6+(Math.random()-.5)*.8)}}return e}()),v(`lowpass`,3800),y(.16),e)},wind(e){let t=v(`lowpass`,260,.8),n=new OscillatorNode(m,{frequency:.07});_(n,y(110),t.frequency),n.start(),_(w(C()),t,y(.35),e)},crickets(e){_(w(function(){let e=m.createBuffer(2,m.sampleRate*13,m.sampleRate);for(let t=0;t<7;t++){let t=3900+Math.random()*900,n=Math.round(13*(1.1+Math.random()*.9)),r=3+Math.floor(Math.random()*2),i=.05+Math.random()**2*.22,a=Math.random();for(let o=0;o<n;o++)if(!(Math.random()<.12))for(let s=0;s<r;s++){let r=Math.floor((o+.1+Math.random()*.03)/n*e.length+s*.031*m.sampleRate),c=Math.floor(.019*m.sampleRate);for(let n=0;n<c&&r+n<e.length;n++){let o=i*Math.sin(n/c*Math.PI)**1.5*Math.sin(n*t*6.283/m.sampleRate)*(.6+s*.13);e.getChannelData(0)[r+n]+=o*Math.sqrt(1-a),e.getChannelData(1)[r+n]+=o*Math.sqrt(a)}}}return e}()),v(`lowpass`,6500),y(.1),e)},birds(e){_(w(function(){let e=m.createBuffer(2,m.sampleRate*31,m.sampleRate),t=Array.from({length:5},()=>({f:2300+Math.random()*2600,pan:Math.random(),near:.05+Math.random()*.14,song:Array.from({length:3+Math.floor(Math.random()*5)},()=>({d:.05+Math.random()*.13,gap:.03+Math.random()*.07,a:.8+Math.random()*.5,z:.75+Math.random()*.6,trill:Math.random()<.3}))}));for(let{f:n,pan:r,near:i,song:a}of t)for(let t=Math.random()*6;t<28;t+=3.5+Math.random()*7){let o=t;for(let t of a){let a=Math.floor(t.d*m.sampleRate),s=Math.floor(o*m.sampleRate),c=0;for(let o=0;o<a;o++){let l=o/a;c+=n*(t.a+(t.z-t.a)*l)*(1+(t.trill?.05*Math.sin(l*t.d*260):0))*6.283/m.sampleRate;let u=i*Math.sin(l*Math.PI)**1.3*(Math.sin(c)+.12*Math.sin(c*2));e.getChannelData(0)[s+o]+=u*Math.sqrt(1-r),e.getChannelData(1)[s+o]+=u*Math.sqrt(r)}o+=t.d+t.gap}}return e}()),v(`lowpass`,7e3),y(.16),e)},space(e){let t=v(`lowpass`,900,.3);_(t,y(.05),e),[[55,.45],[82.4,.55],[110,.6],[164.8,.34],[220,.22],[277.2,.15],[329.6,.13],[493.9,.07]].forEach(([e,n],r)=>{let i=y(n*.25);_(w(b(31+r*7,.12)),y(n),i.gain);for(let[n,a]of[[1,-.6],[1.0035,.6]]){let o=new OscillatorNode(m,{type:r<3?`triangle`:`sine`,frequency:e*n});_(o,i),o.start(),_(i,new StereoPannerNode(m,{pan:a*(r%2?1:-1)*.6}),t)}}),P=y(1),_(P,e)},owl(e){N=y(1),_(N,v(`lowpass`,1500),e)},clock(e){_(w(function(){let e=m.createBuffer(1,m.sampleRate*4,m.sampleRate),t=e.getChannelData(0);for(let e=0;e<4;e++){let n=e%2;for(let[r,i]of[[0,.45],[.021,1]]){let a=Math.floor((e+.2+r+(n?.012:0))*m.sampleRate);for(let[e,r,o]of[[n?118:131,.045,.5],[n?385:440,.022,.6],[n?960:1130,.011,.45],[2350,.004,.25]])for(let n=0;n<r*7*m.sampleRate;n++)t[a+n]+=i*o*Math.min(1,n/30)*Math.exp(-n/r/m.sampleRate)*Math.sin(n*e*6.283/m.sampleRate)}}return e}()),v(`lowpass`,2600),y(.11),e)},hearth(e){k=y(1);let t=new WaveShaperNode(m,{curve:Float32Array.from({length:2049},(e,t)=>Math.tanh((t/1024-1)*7)/7)});M=v(`lowpass`,14e3),j=new PannerNode(m,{panningModel:`equalpower`,distanceModel:`inverse`,refDistance:2,rolloffFactor:.4,positionZ:-2}),_(k,new BiquadFilterNode(m,{type:`highshelf`,frequency:6e3,gain:-2}),t,M,j,y(1.8),e),_(M,y(.95),e),(A=y(1)).connect(k),_(w(function(){let e=m.createBuffer(2,m.sampleRate*31,m.sampleRate),t=[e.getChannelData(0),e.getChannelData(1)];for(let e=0;e<1705;e++){let e=Math.random();if(Math.random()>.55+.45*Math.sin(e*6.283*9)*Math.sin(e*6.283*4+1))continue;let n=I(.25,.75),r=e*30.95,i=B(.1),a=I(4e-4,.003),o=I(.2,.9);t.forEach((e,t)=>z(e,m.sampleRate,r,i*Math.sqrt(t?n:1-n),a,o))}return e}()),A);let n=y(.25),r=y(.1);_(w(b(23,1)),y(.5),n.gain),_(w(b(19,7)),y(.9),r.gain),_(w(C()),v(`lowpass`,170),n,y(.07),A),_(w(C()),v(`bandpass`,330,.6),r,y(.1),A);let i=y(.35);_(w(b(29,2)),y(.8),i.gain),_(w(S()),v(`highpass`,1800),v(`lowpass`,5200),i,y(.008),A)},async piano(e){let t=await(await fetch(`./sounds/piano.ogg`)).arrayBuffer();_(w(await m.decodeAudioData(t)),y(.8),e)}},T={},E={space:1.2,hearth:.5,clock:.9,owl:1.6},D,O,k,A,j,M,N,P,F=1,I=(e,t)=>e+Math.random()*(t-e),L=e=>e*(.25-.75*Math.log(1-Math.random()));function R(e,t,n,r,i=k){let a=m.createBuffer(1,Math.ceil(t*m.sampleRate),m.sampleRate);r(a.getChannelData(0),m.sampleRate);let o=new AudioBufferSourceNode(m,{buffer:a}),s=new StereoPannerNode(m,{pan:n});_(o,s,i),o.onended=()=>s.disconnect(),o.start(e)}function z(e,t,n,r,i,a){let o=Math.floor(n*t),s=0;for(let n=0;n<i*14*t&&o+n<e.length;n++){s+=(Math.random()*2-1-s)*a;let c=n/(i*t);e[o+n]+=r*Math.min(1,(n+1)/5)*(.9*Math.exp(-c)+.1*Math.exp(-c/3))*s}}var B=e=>e*.09/(.09+Math.random()**1.6)*I(.5,1),n={crackle:{next:()=>-Math.log(1-Math.random())/(4+9*F),play(e){let t=I(5e-4,.0032);R(e,t*14,I(-.35,.35),(e,n)=>z(e,n,0,B(.3)*(.45+.55*F),t,I(.25,.9)))}},burst:{next:()=>L(3.4/(.3+.7*F)),play(e){let t=I(.25,1.3),n=Math.round(t*I(14,34)*(.5+.5*F));R(e,t+.05,I(-.3,.3),(e,r)=>{for(let i=0;i<n;i++)z(e,r,t*Math.random()**1.7,B(.19)*(.5+.5*F),I(3e-4,.0018),I(.3,.95))})}},pop:{next:()=>L(4.2/F**1.4),play(e){let t=I(.13,.27)*(.5+.5*F),n=I(.75,1.5);R(e,.4,I(-.25,.25),(e,r)=>{z(e,r,0,t*1.1,I(.0012,.003),I(.4,.8)),Math.random()<.4&&z(e,r,I(.008,.03),t*.7,.0015,.6);for(let[i,a,o]of[[310,.016,.5],[690,.01,.42],[1480,.005,.3],[2700,.0025,.2]]){let s=6.283*i*I(.9,1.1)/n/r;for(let i=0;i<a*7*r;i++)e[i]+=t*o*Math.min(1,i/12)*Math.exp(-i/(a*n*r))*Math.sin(i*s)}for(let n=I(0,7);n>0;n--)z(e,r,I(.03,.36),t*I(.05,.25),9e-4,.7)})}},sizzle:{next:()=>L(9/(.35+.65*F)),play(e){let t=I(1,4),n=I(.017,.042)*(.5+.5*F),r=new AudioBufferSourceNode(m,{buffer:S(),loop:!0,playbackRate:I(.8,1.1)}),i=v(`bandpass`,I(3800,5200),I(.7,1.6));i.frequency.setTargetAtTime(I(4200,7500),e,t/2);let a=y(0),o=new StereoPannerNode(m,{pan:I(-.3,.3)}),s=Math.round(t*45),c=I(.2,.5),l=1,u=Float32Array.from({length:s},(e,t)=>{let r=t/(s-1),i=r<c?Math.sin(r/c*1.5708)**2:Math.cos((r-c)/(1-c)*1.5708)**1.5;return l+=(I(.25,1.6)-l)*.5,n*i*l});u[0]=u[s-1]=0,a.gain.setValueCurveAtTime(u,e,t),_(r,i,a,o,k),r.onended=()=>o.disconnect(),r.start(e,I(0,8)),r.stop(e+t+.05)}},ember:{next:()=>L(.3+.9*F),play(e){let t=I(2600,5200),n=I(.012,.04);R(e,.03,I(-.4,.4),(e,r)=>{for(let i=0;i<e.length;i++)e[i]=n*Math.min(1,i/6)*Math.exp(-i/(.0025*r))*Math.sin(i*t*6.283/r)})}},settle:{next:()=>L(75),play(e){let t=I(.07,.11)*(.6+.4*F);R(e,1.6,I(-.15,.15),(e,n)=>{for(let[r,i]of[[0,1],[I(.12,.3),.55]]){let a=I(72,105),o=Math.floor(r*n),s=0;for(let r=0;r<.35*n;r++)s+=(Math.random()*2-1-s)*.03,e[o+r]+=t*i*Math.min(1,r/(.006*n))*(Math.sin(r*a*6.283/n)+s*2.5)*Math.exp(-r/(.06*n))}for(let t=0;t<45;t++)z(e,n,.02+1.4*Math.random()**2,B(.14),I(5e-4,.003),I(.15,.7))})}}},H={owl:{next:()=>L(70),play:function(e){let t=I(690,780),n=I(.03,.06),r=[[0,.75,1,0],[I(2.6,3.6),.12,.45,0]];r.push([r[1][0]+.42,1.35,.9,1]),R(e,6,I(-.7,.7),(e,i)=>{for(let[a,o,s,c]of r){let r=0,l=Math.floor(o*i);for(let o=0;o<l;o++){let u=o/l,d=c*Math.max(0,1-u*1.5);r+=6.283*t*(.94+.08*Math.sin(u*2.6)+.012*d*Math.sin(o/i*94))/i,e[Math.floor(a*i)+o]+=n*s*Math.sin(u*Math.PI)**.8*(1-.45*d*(.5+.5*Math.sin(o/i*94)))*(Math.sin(r)+.08*Math.sin(r*2))}}},N)},to:()=>N},space:{next:()=>L(16),play:function(e){let t=[659.3,740,880,987.8,1318.5],n=Math.random()<.4?2:1;R(e,7,I(-.8,.8),(e,r)=>{for(let i=0;i<n;i++){let n=t[Math.floor(Math.random()*t.length)],a=Math.floor(i*I(.5,1.1)*r);for(let[t,i,o]of[[1,1.5,.02],[2.004,.8,.006],[3.01,.4,.003]])for(let s=0;a+s<e.length;s++)e[a+s]+=o*Math.min(1,s/(.05*r))*Math.exp(-s/(i*r))*Math.min(1,(e.length-a-s)/r)*Math.sin(s*n*t*6.283/r)}},P)},to:()=>P}},ne={...n,...H},U={},W={},re;function ie(e=1.5){let t=m.currentTime;for(let[n,r]of Object.entries(ne))if(!(H[n]?W[n]&&r.to():W.hearth&&k))delete U[n];else for(U[n]??=t+r.next()*(H[n]?.3:1);U[n]<t+e;)U[n]>=t?r.play(U[n]):U[n]=t,U[n]+=r.next()}function r(e,{strength:t=1}={}){let n=Object.values(e).some(Boolean);if(n||m){m??=new AudioContext,clearTimeout(O),n&&m.resume(),h||(h=y(.8)).connect(m.destination),F=Math.min(1,Math.max(.1,t)),W=e;for(let t of Object.keys(te)){let n=e[t]??0;(n||T[t])&&(T[t]||(T[t]=y(0),T[t].connect(h),E[t]&&(D||(D=new ConvolverNode(m,{buffer:x()})).connect(h),_(T[t],y(E[t]),D)),Promise.resolve(te[t](T[t])).catch(e=>{console.warn(`sound`,t,e),T[t].disconnect(),delete T[t]})),T[t]?.gain.cancelScheduledValues(m.currentTime),T[t]?.gain.setTargetAtTime(n,m.currentTime,n?1.2:.5))}A?.gain.setTargetAtTime(.35+.65*F,m.currentTime,1.5),clearInterval(re),(e.hearth||e.owl||e.space)&&(ie(),re=setInterval(()=>ie(),400)),n||(O=setTimeout(()=>m.suspend(),2500))}}var oe={manor:[0,.4,-5.7],cottage:[-3.6,.4,-.85],chalet:[3.45,.45,-1.05]},G={x:0,y:0,z:-2};function se({fire:e,ears:t}){if(!j)return;let[n,r,i]=[0,0,-2];if(e){let a=t.elements,[o,s,c]=[e[0]-a[12],e[1]-a[13],e[2]-a[14]];[n,r,i]=[0,4,8].map(e=>o*a[e]+s*a[e+1]+c*a[e+2])}if(Math.abs(n-G.x)+Math.abs(r-G.y)+Math.abs(i-G.z)<.02)return;Object.assign(G,{x:n,y:r,z:i});let a=m.currentTime;for(let[e,t]of[[j.positionX,n],[j.positionY,r],[j.positionZ,i]])e.setTargetAtTime(t,a,.03);let o=Math.max(0,i/Math.hypot(n,r,i));M.frequency.setTargetAtTime(14e3-8500*o,a,.05)}var K;function ce(e,t,n){if(!m||m.state!==`running`||!e&&!K||!h)return;let r=m.currentTime;if(!e||!n){K.level.gain.setTargetAtTime(0,r,.6);return}if(!K){let e=new PannerNode(m,{panningModel:`HRTF`,rolloffFactor:0,positionZ:-5}),t=y(0);_(t,e,h);let n=Object.fromEntries([`saucer`,`engine`,`whoosh`].map(e=>{let n=y(0);return n.connect(t),[e,n]})),r=y(26);_(w(b(17,.5)),r);let i=new OscillatorNode(m,{frequency:5.2}),a=y(5);_(i,a),i.start();for(let[e,t]of[[294,.1],[441,.05],[147,.12]]){let i=new OscillatorNode(m,{frequency:e});r.connect(i.frequency),a.connect(i.frequency),_(i,y(t),n.saucer),i.start()}for(let[e,t]of[[58,.2],[87.4,.12],[116.6,.06]]){let r=new OscillatorNode(m,{type:`triangle`,frequency:e});_(r,y(t),n.engine),r.start()}_(w(C()),v(`lowpass`,420),y(.5),n.engine),_(w(S()),v(`bandpass`,900,.7),y(.35),n.whoosh),_(w(C()),v(`lowpass`,700),y(.6),n.whoosh),K={spot:e,level:t,voices:n}}let i=n.matrixWorld.elements,a=t.elements,o=[0,1,2].map(t=>i[t]*e.at[0]+i[t+4]*e.at[1]+i[t+8]*e.at[2]+i[t+12]-a[t+12]),[s,c,l]=[0,4,8].map(e=>o[0]*a[e]+o[1]*a[e+1]+o[2]*a[e+2]),u=Math.hypot(s,c,l);for(let[e,t]of[[K.spot.positionX,s],[K.spot.positionY,c],[K.spot.positionZ,l]])e.setTargetAtTime(t/u*5,r,.05);K.level.gain.setTargetAtTime(Math.min(1,20/u)**1.2*e.loud,r,.12);for(let[t,n]of Object.entries(K.voices))n.gain.setTargetAtTime(+(t===e.kind),r,.4)}var q,J=[];function le(e,t,n){let r=(n,r,i,a)=>{let o=Math.floor(n*t),s=Math.random()*6.28;for(let n=0;n<i*7*t&&o+n<e.length;n++)e[o+n]+=a*Math.min(1,n/9)*Math.exp(-n/(i*t))*Math.sin(s+n*r*6.283/t)},i=(n,r,i,a)=>{let o=Math.floor(n*t),s=0,c=0;for(let n=0;n<r*t&&o+n<e.length;n++){let l=Math.random()*2-1;s+=(l-s)*a,c+=(s-c)*.12;let u=n/(r*t);e[o+n]+=i*(s-c)*Math.sin(u*Math.PI)**2*(.5+.5*Math.random())}};n&&(r(0,I(62,84),.045,.42),r(.004,I(130,190),.022,.3));for(let[n,i]of[[0,1],[I(.07,.11),.55]]){z(e,t,n,.5*i,.0035,.35);for(let e of[820,1730,2650])r(n,e*I(.85,1.15),I(.006,.016),.12*i)}let a=n?9:6;for(let e=0;e<a;e++){let e=.02+.3*Math.random()**1.4,t=I(1500,4300),n=.34*Math.random()**1.5*Math.exp(-e*4);for(let i of[1,1.47,2.09,2.76])r(e,t*i*I(.97,1.03),I(.01,.045)/i,n/i)}i(.02,I(.22,.34),.1,.75)}function ue({at:e,loud:t},n){if(!m||m.state!==`running`||!Object.values(W).some(Boolean))return;if(!J.length){for(let e=0;e<11;e++){let t=m.createBuffer(1,m.sampleRate*.7,m.sampleRate),n=t.getChannelData(0);if(e<10)le(n,m.sampleRate,e<7);else{z(n,m.sampleRate,0,.6,.003,.4);for(let[e,t,r]of[[210,.05,.5],[540,.028,.28],[1240,.03,.2],[2870,.05,.12]])for(let i=0;i<t*7*m.sampleRate;i++)n[i]+=r*Math.min(1,i/12)*Math.exp(-i/(t*m.sampleRate))*Math.sin(i*e*6.283/m.sampleRate)}J.push(t)}let e=m.createBuffer(2,m.sampleRate*2,m.sampleRate);for(let t=0;t<2;t++){let n=e.getChannelData(t),r=0;for(let e=0;e<n.length;e++){let t=e/m.sampleRate;r+=(Math.random()*2-1-r)*(.1+.5*Math.exp(-t*4)),n[e]=t<.012?0:r*Math.exp(-t*3.6)*Math.min(1,(2-t)*4)}}q=new ConvolverNode(m,{buffer:e}),_(q,y(.55),h)}let r=n.elements,i=[e[0]-r[12],e[1]-r[13],e[2]-r[14]],[a,o,s]=[0,4,8].map(e=>i[0]*r[e]+i[1]*r[e+1]+i[2]*r[e+2]),c=Math.hypot(a,o,s),l=t>2,u=new AudioBufferSourceNode(m,{buffer:J[l?10:t<.8?7+Math.floor(Math.random()*3):Math.floor(Math.random()*7)],playbackRate:I(.93,1.08)}),d=new PannerNode(m,{panningModel:`HRTF`,distanceModel:`inverse`,refDistance:1.6,rolloffFactor:1.1,positionX:a,positionY:o,positionZ:s}),f=y((l?.3:.17+.09*t)*I(.8,1.1)),p=v(`lowpass`,Math.max(2600,11e3-c*900)),g=y(.3);_(u,f,p,d,h),_(p,g,q),u.onended=()=>{d.disconnect(),g.disconnect()},u.start()}var Y={storm:{label:`Stormy`,warm:1,sky:null,sun:null,view:null,seen:1,wet:1,rain:1,snow:0,flash:!0,sound:{rain:1,wind:1,hearth:.9},thunder:!0},sunny:{label:`Sunny`,warm:.16,sky:[2.4,2.2,1.95],sun:[.85,.68,.48],view:`sunny`,seen:.17,wet:0,rain:0,snow:0,sound:{piano:.6,birds:.5,hearth:.65}},dusk:{label:`Dusk`,warm:.85,sky:[.72,.54,.62],sun:[.22,.075,.025],view:`dusk`,seen:.05,wet:0,rain:0,snow:0,sound:{crickets:.7,wind:.15,hearth:.8}},fog:{label:`Foggy`,warm:.75,sky:[1,1.12,1.2],sun:null,view:`fog`,seen:.062,wet:.6,rain:.35,snow:0,sound:{rain:.4,wind:.25,hearth:.8}},snow:{label:`Snowy`,warm:.8,sky:[1.4,1.65,2],sun:null,view:`snow`,seen:.085,wet:0,rain:0,snow:1,sound:{wind:.55,hearth:1}},night:{label:`Night`,warm:.7,fire:.45,sky:null,sun:null,view:null,seen:1,wet:0,rain:0,snow:0,flash:!1,sound:{crickets:.12,owl:.5,wind:.2,hearth:.8}}},de={storm:{label:`Storm cloud`,sound:{space:.8,wind:.5,hearth:.9}},sunny:{label:`Golden`,sound:{space:.7,hearth:.8}},dusk:{label:`Rose cloud`,sound:{space:1,hearth:.8}},fog:{label:`Teal mist`,sound:{space:1,wind:.12,hearth:.8}},snow:{label:`Icy`,sound:{space:.9,wind:.25,hearth:.9}},night:{label:`Deep space`,sound:{space:.9,hearth:.8}}},et=1.25,tt=`
varying vec2 vUv; varying vec3 vLocal; varying vec3 vRay;
uniform vec3 uCam;
void main(){
  vUv = uv; vLocal = position; vRay = position - uCam;
  gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.);
}`,nt=`
precision highp float;
varying vec2 vUv; varying vec3 vLocal; varying vec3 vRay;
uniform sampler2D tWarm, tSky, tSun, tMask, tStorm, tBolts, tTrees, tView;
uniform vec4 uMaskRect, uPane, uRows, uFlash, uBolt;
uniform float uTime, uWarm, uAmbient, uFade, uSeen, uWet, uRain, uSnow, uCalm;
uniform vec3 uSky, uSun;
uniform vec3 uCam;

float h1(float n){ return fract(sin(n * 127.1) * 43758.5453); }
float h2(vec2 p){ p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
vec3 h3(vec2 p){ vec3 q = fract(vec3(p.xyx) * vec3(.1031, .1030, .0973)); q += dot(q, q.yxz + 33.33); return fract((q.xxy + q.yzz) * q.zyx); }
float noise(vec2 p){
  vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f);
  return mix(mix(h2(i), h2(i + vec2(1, 0)), f.x), mix(h2(i + vec2(0, 1)), h2(i + 1.), f.x), f.y);
}
vec3 tone(vec3 x){ return clamp((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0., 1.); }
// The layers hold x / (1 + x), gamma encoded: fine steps in the shadows, and room for a flame.
vec3 light(vec3 t){ vec3 x = pow(t, vec3(2.2)); return x / max(1. - x, .004); }

vec2 toUv(vec3 d){ return vec2(atan(d.x, -d.z) / 6.2831853 + .5, asin(clamp(d.y, -1., 1.)) / 3.14159265 + .5); }

// The storm in direction d (any length). lod blurs it. The trees stand in three depths, each with more
// rain in front of it than the one before.
vec3 storm(vec3 d, float lod){
  d = normalize(d);
  float az = atan(d.x, -d.z);
  float up = asin(clamp(d.y, -1., 1.));
  vec2 uv = vec2(fract(az / 6.2831853) - .5, up / 3.14159265 + .5);
  uv.x = az / 6.2831853 + .5;
  vec4 t = textureLod(tStorm, uv, lod);
  float cloud = t.r * t.r;
  // Lightning inside the cloud: brightest around the strike, picking out the shapes of the clouds.
  float da = az - uFlash.y;
  float near = exp(-da * da * 2.6) * exp(-pow(max(up - .28, 0.) * 2.1, 2.));
  vec3 cold = vec3(.70, .80, 1.);
  float strike = uFlash.x * (.20 + 1.5 * near);
  vec3 skyc = (cloud * .85 + .035) * vec3(.52, .74, 1.05) * uAmbient + cold * (cloud * 3.6 + cloud * cloud * 9. + .06) * strike;
  if (uBolt.x > 0.) {
    vec2 b = vec2((az - uBolt.y) / .34 + .5, up / .55);
    if (b.x > 0. && b.x < 1. && b.y > 0. && b.y < 1.) {
      float v = textureLod(tBolts, vec2((b.x + uBolt.z) / 3., b.y), lod * .4).r;
      skyc += cold * (v * v * 45. + v * 2.2) * uBolt.x;
    }
  }
  // Rain hangs in the air: everything far off sinks into it, and it lights up with the flash.
  vec3 haze = vec3(.030, .043, .062) * uAmbient + cold * .22 * strike;
  if (uCalm > 0.) {
    // A clear night instead: stars, a small moon, and what is left of the clouds, thin and lit by it.
    float off = distance(d, normalize(vec3(-.30, .42, -1.)));
    float thin = smoothstep(.25, .85, t.r) * .5;
    vec3 moon = vec3(.80, .88, 1.);
    vec2 g = vec2(az * cos(up), up) * 70.;
    vec3 r = h3(floor(g) + vec2(213., 171.));
    float star = smoothstep(.09, .0, length(fract(g) - .2 - r.xy * .6)) * step(.88, r.z) * (.7 + .3 * sin(uTime * (1. + 2. * r.x) + r.y * 40.));
    skyc = mix(vec3(.030, .046, .082), vec3(.008, .014, .034), smoothstep(0., .8, up)) + thin * moon * (.022 + .10 * exp(-off * 4.));
    skyc += star * .32 * (1. - thin) * smoothstep(.05, .4, up) * step(lod, 1.);
    skyc += moon * (smoothstep(.0135, .0115, off) * 1.6 + exp(-off * 14.) * .07);
    haze = vec3(.022, .032, .050);
  }
  vec3 c = mix(skyc, haze * 1.15, exp(-max(up, 0.) * 26.) * .34);
  float lift = clamp((up + .1) * 1.6, 0., 1.);
  float gust = noise(vec2(uTime * .35, az * 1.5)) * lift;
  vec2 sway = vec2((sin(uTime * 1.1 + up * 6.) * .5 + sin(uTime * 2.7 + up * 17. + az * 9.) * .25) * .010 * gust, 0.);
  vec2 q = vec2(az / 2.617994 + .5, (up + .1047) / .872665);
  bool wood = abs(q.x - .5) < .495 && q.y > 0. && q.y < 1.;
  if (wood && up > -.012) c = mix(c, haze * .42, textureLod(tTrees, q + sway * .2, lod * .8).r);
  // A lawn running down to the trees, wet enough to shine a little.
  if (up < 0.) {
    float dist = 1.6 / max(-d.y, .004); // the window stands a little above the garden
    vec2 g = d.xz / max(-d.y, .004) * 1.6;
    float grass = noise(g * 1.3) * .5 + noise(g * 5.) * .3 + noise(g * 17.) * .2 * smoothstep(30., 5., dist);
    vec3 lawn = haze * (.16 + .26 * grass);
    c = mix(lawn, haze * .72, smoothstep(8., 90., dist));
  }
  if (wood) {
    c = mix(c, haze * .17, textureLod(tTrees, q + sway * .5, lod * .8).g);
    c = mix(c, haze * .04, textureLod(tTrees, q + sway, lod * .7).b);
  }
  return c;
}

// Whatever is out there: the live storm, or a photographed landscape in calmer moods.
vec3 scene(vec3 d, float lod){
  if (uSeen <= 0.) return storm(d, lod);
  d = normalize(d);
  vec2 uv = vec2(atan(d.x, -d.z) / 6.2831853 + .5, (asin(clamp(d.y, -1., 1.)) * 57.29578 + 20.) / 110.);
  // The picture stops 20 degrees below the horizon: from there down, fold its lowest 6 degrees back and forth, for more ground instead of streaks.
  float v = uv.y < 0. ? .055 - abs(mod(-uv.y, .11) - .055) : uv.y;
  return light(textureLod(tView, vec2(uv.x, clamp(v, .002, .998)), lod).rgb) * uSeen;
}

// Rain in the air, seen best when lightning is behind it.
float rainfall(vec3 ray){
  vec2 k = vec2(atan(ray.x, -ray.z), ray.y / length(ray.xz));
  float fall = 0.;
  for (int n = 0; n < 3; n++) {
    float f = float(n);
    vec2 g = vec2((k.x + k.y * (.05 + .02 * f)) * (70. + 45. * f), k.y * (3.2 + f) + uTime * (5.2 - f * .8));
    float id = floor(g.x);
    g.y += h1(id + f * 31.) * 7.;
    float cell = h2(vec2(id, floor(g.y)) + f * 7.);
    float y = fract(g.y);
    fall += step(.55, cell) * smoothstep(.5, .1, abs(fract(g.x) - .5)) * smoothstep(0., .5, y) * smoothstep(1., .6, y) * (.5 - .12 * f);
  }
  return fall * smoothstep(3., 1.2, abs(k.y));
}

// Snow: soft flakes in five depths, the nearer ones larger and quicker, all wandering as they come down.
float snowfall(vec3 ray){
  vec2 k = vec2(atan(ray.x, -ray.z), ray.y / length(ray.xz));
  float c = 0.;
  for (int n = 0; n < 5; n++) {
    float f = float(n);
    float s = 9. + 8. * f;
    vec2 g = vec2(k.x * s + .5 * sin(uTime * (.35 + .07 * f) + k.y * 3. + f * 2.) + uTime * .12, k.y * s + uTime * (1.0 + .25 * f));
    vec2 id = floor(g);
    vec3 r = h3(id + f * 19.);
    float d = length(fract(g) - .5 - (r.xy - .5) * .6);
    float rad = .05 + .07 * r.z;
    c += step(.35, r.z) * smoothstep(rad, rad * .25, d) * (.9 - .13 * f);
  }
  return c * smoothstep(4., 1.5, abs(k.y));
}

vec3 weather(vec3 c, vec3 ray){
  vec3 haze = scene(vec3(ray.x, .25 * length(ray.xz), ray.z), 6.);
  if (uRain > 0.) c += haze * rainfall(ray) * .16 * uRain;
  if (uSnow > 0.) c = mix(c, haze * 1.15 + .12, min(1., snowfall(ray)) * .85 * uSnow);
  return c;
}

`,rt=`${nt}
#ifdef PANE
// Drops clinging to the pane. p in metres; returns slope in xy and cover in z.
vec3 beads(vec2 p, float px, float size, float seed, float keep){
  vec2 g = p / size, id = floor(g);
  vec3 out3 = vec3(0.);
  vec3 r = h3(id + seed);
  float age = fract(uTime * (.012 + .02 * r.z) + r.x * 7.);
  float live = step(1. - keep, fract(r.y * 17.3 + floor(uTime * (.012 + .02 * r.z) + r.x * 7.) * .37));
  float rad = (.10 + .30 * r.z * r.z) * smoothstep(0., .12, age) * (1. - smoothstep(.93, 1., age));
  vec2 c = .5 + (r.xy - .5) * (1. - 2. * rad) * .9;
  vec2 q = (fract(g) - c) / max(rad, .001);
  q.y *= q.y > 0. ? .78 : 1.05;
  q.x += .15 * sin(r.x * 40. + q.y * 2.);
  q += (vec2(noise(p / size * 5. + 9.), noise(p / size * 5. + 31.)) - .5) * .34; // never a perfect circle
  float l = length(q);
  float aa = clamp(px / (rad * size + 1e-5), .15, .8);
  float m = (1. - smoothstep(1. - aa, 1. + aa * .4, l)) * live;
  return vec3(q * l, m * smoothstep(.9, 2.2, rad * size / px));
}

// Drops that gather, let go and run, each leaving a wet track.
vec4 runner(vec2 p, float w, float seed){
  float col = floor(p.x / w);
  vec3 r = h3(vec2(col, seed));
  float H = 1.5 + r.x;
  float speed = .035 + .07 * r.y;
  float t = uTime * speed + r.z * 9.;
  float fall = t + .10 * sin(t * 23. + r.x * 6.) * .5 + .045 * sin(t * 61.);
  float y = fract(-(p.y + fall) / H + r.y * 5.) * H; // 0 at the drop, growing upwards behind it
  float back = H - y;
  float lane = floor((p.y + fall) / H - r.y * 5.);
  float cx = (.5 + .30 * (h1(col * 3.7 + lane) - .5) + .10 * sin(p.y * 31. + r.x * 20.) + .05 * sin(p.y * 83. + r.y * 9.)) * w;
  float dx = p.x - col * w - cx;
  float on = step(.12, h1(col * 9.1 + lane * 5.3 + seed));
  float R = .0060 + .0034 * r.z;
  vec2 q = vec2(dx, back - R) / R;
  q.y *= q.y > 0. ? .62 : 1.;
  float l = length(q);
  float head = 1. - smoothstep(.75, 1.05, l);
  float len = .55 + .5 * r.y;
  float track = smoothstep(R * .85, R * .45, abs(dx)) * smoothstep(len, 0., back) * step(R, back);
  // Beads left behind in the track.
  float k = floor(p.y / .013);
  float rb = R * (.25 + .4 * h1(k + col * 7.)) * smoothstep(len, .05, back);
  vec2 qb = vec2(dx + (h1(k * 3. + col) - .5) * R * .7, (fract(p.y / .013) - .5) * .013) / max(rb, 1e-5);
  float lb = length(qb), bead = (1. - smoothstep(.7, 1.05, lb)) * step(R * 2., back);
  vec3 n = mix(vec3(dx / R * .5, 0., 0.) * track, vec3(qb * lb, 1.), bead);
  n = mix(n, vec3(q * l, 1.), head);
  return vec4(n.xy, max(head, bead) * on, track * on);
}

vec3 pane(vec3 ray){
  float t = (uPane.x - uCam.z) / ray.z;
  vec2 p = (uCam + ray * t).xy;
  // Old hand-blown glass: every quarry sits at its own slight angle and bends the view differently.
  float lw = uPane.z;
  float i = floor((p.x + uPane.y) / lw);
  float u = (p.x + uPane.y - i * lw - uPane.w) / ((lw - 2. * uPane.w) / 4.);
  float top = step(uRows.y, p.y);
  float dz = (lw - 2. * uPane.w) / 4. * 1.42;
  float v = (p.y - mix(uRows.x, uRows.z, top)) / dz;
  vec2 q = floor(vec2(v - u, v + u)) + i * 13. + top * 57.;
  vec2 tilt = (h3(q).xy - .5) * .014 + (vec2(noise(p * 21.), noise(p * 21. + 40.)) - .5) * .009;

  if (uWet <= 0.) return weather(scene(ray + vec3(tilt * .35, 0.) * -ray.z, .2), ray);
  float px = length(fwidth(p)) * .7;
  // Distance to the nearest lead, and to the lower leads where water gathers.
  vec2 e = fract(vec2(v - u, v + u));
  float quarry = (lw - 2. * uPane.w) / 4. * .8176; // height of a unit cell, measured across the lead
  float lead = min(min(e.x, 1. - e.x), min(e.y, 1. - e.y)) * quarry - .0042;
  float low = min(e.x, e.y) * quarry - .0042;
  vec3 a = beads(p, px, .036, 3., .72), b = beads(p + .37, px, .019, 11., .55);
  vec4 r = runner(p, .047, 5.), s = runner(p + vec2(.021, .7), .069, 23.);
  float wet = max(r.w, s.w);
  vec3 drop = a.z > b.z ? a : b;
  drop.z *= 1. - wet;
  drop = mix(drop, vec3(r.xy, 1.), r.z);
  drop = mix(drop, vec3(s.xy, 1.), s.z);
  drop.z *= smoothstep(.0, .004, lead);
  // Water held along the lower leads of every quarry.
  float pool = .0035 + .0075 * pow(noise(p * vec2(46., 46.) + q), 2.);
  float held = smoothstep(pool, pool * .6, low);
  drop = mix(drop, vec3((noise(p * 90.) - .5) * .8, .9 - 1.7 * low / pool, 1.), held * .85);
  float mist = (.55 + .45 * noise(p * 3.)) * (1. - .85 * wet);

  drop.z *= uWet;
  mist *= uWet;
  if (uSeen > 0.) tilt *= .35;
  vec3 through = scene(ray + vec3(tilt + r.xy * r.w * .05 + s.xy * s.w * .05, 0.) * -ray.z, .6 + 2.2 * mist);
  through *= 1. - .10 * mist;
  // A drop is a tiny lens: the scene upside down, dark at its rim.
  vec3 lens = scene(vec3(ray.x / -ray.z - drop.x * .95, ray.y / -ray.z - drop.y * .75 + .16, -1.), 2.6);
  float rim = smoothstep(1.05, .35, length(drop.xy));
  lens *= .62 + .55 * rim;
  lens += vec3(1., .5, .2) * .035 * smoothstep(.16, .0, length(drop.xy - vec2(.38, -.42))) * uWarm;
  vec3 c = mix(through, min(lens, through * 2.2 + .03), drop.z * .85); // water shows by bending the view, not by glowing

  return mix(weather(c, ray), c, drop.z);
}
#endif

vec3 outside(vec3 ray){
#ifdef PANE
  return pane(ray);
#else
  return weather(scene(ray + (vec3(noise(ray.xy * 60.), noise(ray.yz * 60. + 9.), 0.) - .5) * .0025 * length(ray), .3), ray);
#endif
}

void main(){
  vec3 ray = normalize(vRay);
  // Candles waver a little out of step with each other around the room.
  float f = uTime * 1.7;
  float flicker = 1. + .05 * (noise(vec2(f, 1.)) - .5) + .05 * (noise(vec2(f * 2.9, 7.)) - .5) * sin(vUv.x * 25. + 2.);
  vec3 warm = light(texture2D(tWarm, vUv).rgb) * uWarm * flicker;
  vec3 sky = light(texture2D(tSky, vUv).rgb) * (uSky + uFlash.x * uFlash.z * vec3(.85, .95, 1.1));
  float glass = 0.;
#ifdef GLASS
  vec2 m = (vUv - uMaskRect.xy) / uMaskRect.zw;
  if (m.x > 0. && m.x < 1. && m.y > 0. && m.y < 1.) glass = texture2D(tMask, m).r;
  warm *= 1. - glass * (uSeen > 0. ? .9 : .45); // candles mirrored in the panes: faint at night, lost by day
#endif
  vec3 c = warm + sky;
  if (uSun.r > 0.) c += light(texture2D(tSun, vUv).rgb) * uSun;
  // Highlights are eased off by brightness, not channel by channel, so that firelight stays amber and sunlit cloth keeps its color.
  float l = dot(c, vec3(.2126, .7152, .0722));
  if (l > .3) c *= (.3 + (l - .3) / (1. + (l - .3) * .75)) / l;
#ifdef GLASS
  if (glass > .004) c += outside(ray) * glass;
#endif
  c = pow(tone(c * uFade), vec3(1. / 2.2));
  c += (h2(gl_FragCoord.xy) - .5) / 255. * 1.6;
  gl_FragColor = vec4(c, 1.);
}`,it=new t;async function X(e,{format:t,filter:n=!0,wrap:r}={}){let i=await it.loadAsync(e);return i.colorSpace=``,t&&(i.format=t),i.anisotropy=4,i.generateMipmaps=n,i.minFilter=n?o:a,r&&(i.wrapS=u),i}function at(e){let t=4,n=[],r=0;return(i,a)=>{if(!a){t=Math.max(t,i+4),e.uFlash.value.x=e.uBolt.value.x=0,n=[];return}if(i>t){r=i;let a=1+Math.floor(Math.random()*3),o=.45+Math.random()*.55;n=Array.from({length:a},(e,t)=>({at:t*.36+Math.random()*.08,p:o*(t?.35+Math.random()*.5:.85)})),e.uFlash.value.y=(Math.random()-.5)*1.3,e.uBolt.value.y=e.uFlash.value.y,e.uBolt.value.z=Math.floor(Math.random()*3),e.uBolt.value.w=Math.random()<.4?o:0,function(e,t){if(!T.rain||m.state!==`running`)return;let n=1.2+(1-e)*4+Math.random(),r=m.currentTime+n,i=new AudioBufferSourceNode(m,{buffer:C(),loop:!0}),a=v(`lowpass`,120+500*e*e,.3);a.frequency.setTargetAtTime(70,r+.4,1.3);let o=y(0);o.gain.setValueAtTime(0,r);let s=r,c=4+Math.floor(Math.random()*4);for(let t=0;t<c;t++)o.gain.linearRampToValueAtTime((.5+.9*e)*(1-t/(c+1))*(.6+Math.random()*.4),s+.09+t*.05),s+=.35+Math.random()*.5,o.gain.linearRampToValueAtTime(.18*e,s);o.gain.setTargetAtTime(0,s,1.4),_(i,a,o,new StereoPannerNode(m,{pan:t*.5}),h),i.start(r,Math.random()*8),i.stop(s+8)}(o,e.uFlash.value.y),t=i+9+Math.random()*17}let o=0;for(let{at:e,p:t}of n){let n=i-r-e;n>0&&(o=Math.max(o,t*Math.min(1,n/.05)*Math.exp(-n*4.2)))}e.uFlash.value.x=o,e.uBolt.value.x=e.uBolt.value.w*Math.max(0,1-Math.max(0,i-r-.12)*3.2)*Math.min(1,(i-r)/.04)*+(i>r)}}var Z=new Map,Q=e=>(Z.has(e)||Z.set(e,X(`./views/${e}.webp`,{wrap:!0})),Z.get(e)),$=new e(new Uint8Array([0,0,0,255]),1,1);$.needsUpdate=!0;var ot=(e,t,n)=>e+(t-e)*n;function st(e){let t=new ae,{userData:n}=t;n.photo=!0;let r={tWarm:{value:$},tSky:{value:$},tSun:{value:$},tMask:{value:$},tStorm:{value:$},tTrees:{value:$},tBolts:{value:$},tView:{value:$},uFlash:{value:new i},uBolt:{value:new i},uMaskRect:{value:new i},uPane:{value:new i},uRows:{value:new i},uTime:{value:0},uWarm:{value:1},uAmbient:{value:1},uFade:{value:0},uSeen:{value:0},uWet:{value:1},uRain:{value:1},uSnow:{value:0},uCalm:{value:0},uSky:{value:new V},uSun:{value:new V},uCam:{value:new V}};n.uniforms=r;let a=new c(new d,null);a.matrixAutoUpdate=!1,a.frustumCulled=!1,a.renderOrder=-10,a.visible=!1,t.add(a);let o=at(r),u=new l,m,h=null,g=null,_=0,v=1,y=0;async function b(t){let n=m.seats[t],i=`${e}/${n.dir}`,[o,c,u,p,g]=await Promise.all([X(`${i}/warm.webp`),X(`${i}/sky.webp`),X(`${i}/sun.webp`),n.mask?X(`${i}/mask.webp`,{format:f}):$,fetch(`${i}/depth.bin`).then(e=>e.arrayBuffer())]);return()=>{for(let[e,t]of[[`tWarm`,o],[`tSky`,c],[`tSun`,u],[`tMask`,p]])r[e].value!==$&&r[e].value.dispose(),r[e].value=t;n.mask&&r.uMaskRect.value.set(...n.mask);let e=new l().makeRotationY(-n.turn*Math.PI/180).setPosition(...n.at);a.geometry.dispose(),a.geometry=function(e,t,n){let r=new Float32Array(395523),i=new Float32Array(263682),a=(r,i)=>e[Math.min(n-1,Math.max(0,i))*t+(r%t+t)%t];for(let e=0,o=0;e<=256;e++)for(let s=0;s<=512;s++,o++){let c=s/512,l=e/256,u=c*t-.5,d=l*n-.5,f=u-Math.floor(u),p=d-Math.floor(d),[m,h]=[Math.floor(u),Math.floor(d)],g=(a(m,h)*(1-f)+a(m+1,h)*f)*(1-p)+(a(m,h+1)*(1-f)+a(m+1,h+1)*f)*p,_=(c-.5)*Math.PI*2,v=(.5-l)*Math.PI;r[o*3]=Math.sin(_)*Math.cos(v)*g,r[o*3+1]=Math.sin(v)*g,r[o*3+2]=-Math.cos(_)*Math.cos(v)*g,i[o*2]=c,i[o*2+1]=1-l}let o=new Uint32Array(786432);for(let e=0,t=0;e<256;e++)for(let n=0;n<512;n++){let r=e*513+n,i=r+512+1;o.set([r,i,r+1,r+1,i,i+1],t),t+=6}let c=new d;return c.setAttribute(`position`,new s(r,3)),c.setAttribute(`uv`,new s(i,2)),c.setIndex(new s(o,1)),c}(Float32Array.from(new Uint16Array(g),e=>e/4096),...m.depth).applyMatrix4(e),a.matrix.makeTranslation(0,et,0).multiply(e.invert()),a.matrixWorldNeedsUpdate=!0,h=t,a.visible=!0}}async function x(e){let t=Y[e],[n,i,a,o]=await Promise.all(t.view?[Q(m.views?.[e]??t.view)]:[$,Q(`storm`),Q(`trees`),Q(`bolts`)]);return()=>{r.tView.value=n,i&&(Object.assign(r.tStorm,{value:i}),Object.assign(r.tTrees,{value:a}),Object.assign(r.tBolts,{value:o}));let s=m.tune?.[e]??{};r.uWarm.value=m.warm*t.warm*(s.warm??1),t.sky?r.uSky.value.set(...t.sky).multiplyScalar((m.day??1)*(s.sky??1)):r.uSky.value.set(...m.night).multiplyScalar(m.ambient),r.uSun.value.set(...t.sun??[0,0,0]),r.uSeen.value=t.view?t.seen:0,r.uWet.value=t.wet,r.uRain.value=t.rain,r.uSnow.value=t.snow,r.uCalm.value=t.view||t.flash?0:1,r.uFlash.value.z=m.flash,g=e}}return a.onBeforeRender=(e,t,i)=>{let s=n.clock??performance.now()/1e3;s!==y&&(r.uFade.value=n.clock==null?ot(r.uFade.value,v,1-Math.exp(-Math.min(.1,s-y)*7)):1,y=s),r.uTime.value=s%3600,n.clock??o(s,Y[g]?.flash),r.uCam.value.setFromMatrixPosition(i.matrixWorld).applyMatrix4(u.copy(a.matrixWorld).invert()),a.material.uniformsNeedUpdate=!0},a.onAfterRender=e=>e.clearDepth(),n.info=(async()=>{m=await(await fetch(`${e}/place.json`)).json(),n.seats=m.seats.map(e=>e.label),m.pane&&r.uPane.value.set(...m.pane),m.rows&&r.uRows.value.set(...m.rows),r.uAmbient.value=m.ambient,a.material=new p({defines:{...m.seats.some(e=>e.mask)&&{GLASS:1},...m.pane&&{PANE:1}},vertexShader:tt,fragmentShader:rt,uniforms:r,side:2})})(),n.move=async(e,t)=>{let r=++_;if(await n.info,e=Math.min(e,m.seats.length-1),r!==_||e===h&&t===g)return;let i=await Promise.all([e!==h&&b(e),t!==g&&x(t)]);if(r===_){if(h!==null&&(v=0,await new Promise(e=>setTimeout(e,350)),r!==_))v=1;else{for(let e of i)e&&e();n.now={seat:e,mood:t},v=1}}},t}export{at as a,ot as c,de as d,oe as f,r as g,se as h,$ as i,Q as l,ce as m,tt as n,X as o,ue as p,nt as r,st as s,et as t,Y as u};