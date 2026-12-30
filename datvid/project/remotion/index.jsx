import React from 'react';
import {AbsoluteFill, Composition, Sequence, OffthreadVideo, Img, staticFile, registerRoot, getInputProps, useCurrentFrame} from 'remotion';
function Shot({c,p}){
 const f=useCurrentFrame();
 const sub=c.captions.find(x=>x.start<=f && f<x.end);
 const media={src:staticFile(c.src),style:{width:'100%',height:'100%',objectFit:p.fit}};
 const style={position:'absolute',left:'7%',right:'7%',textAlign:'center',color:p.color,fontFamily:p.font,fontSize:p.fontSize,fontWeight:700,whiteSpace:'pre-line',textShadow:'0 2px 8px black'};
 return <AbsoluteFill style={{background:p.background}}>
 {/\.(png|jpg|jpeg|webp)$/i.test(c.src)?<Img {...media}/>:<OffthreadVideo {...media} startFrom={c.inFrame} muted={!p.audio} volume={c.volume}/>}
 {c.title && <div style={{...style,top:'10%'}}>{c.title}</div>}
 {sub && <div style={{...style,bottom:p.bottom}}><span style={{background:'#000b',padding:8}}>{sub.text}</span></div>}
 </AbsoluteFill>
}
function Film({p}){let pos=0;return <AbsoluteFill>{p.clips.map((c,index)=>{
 const from=pos; pos+=c.frames;
 return <Sequence key={index} from={from} durationInFrames={c.frames}><Shot c={c} p={p}/></Sequence>
})}</AbsoluteFill>}
function Root(){const p=getInputProps().p;return <Composition id="Film" component={Film} defaultProps={{p}} width={p.width} height={p.height} fps={p.fps} durationInFrames={p.clips.reduce((a,c)=>a+c.frames,0)}/>}
registerRoot(Root);
