// Attach a fresh GLTFLoader result, in metres and Y-up. Call update after character posing.
export function attachLob(gltf, head) {
  const root = gltf.scene;
  const chains = Array.from({length:13}, (_,j)=>Array.from({length:5}, (_,i)=>{
    const bone=root.getObjectByName('Lob_'+String(j).padStart(2,'0')+'_'+i);
    if (!bone) throw Error('Expected H01 rig');
    return {bone,a:[0,0,0],v:[0,0,0]};
  }));
  head.add(root);
  root.traverse(o=>{ if(o.isSkinnedMesh)o.frustumCulled=false; });
  const q=head.quaternion.clone(), prev=q.clone(), dq=q.clone();
  const pos=head.position.clone(), old=pos.clone(), velocity=pos.clone();
  head.getWorldQuaternion(prev);head.getWorldPosition(old);
  let t=0;
  const clamp=(a,b)=>Math.max(-b,Math.min(b,a));
  return {
    update(dt) {
      if (!(dt>0))return;
      head.getWorldQuaternion(q);head.getWorldPosition(pos);
      dq.copy(prev).invert().multiply(q);
      velocity.copy(pos).sub(old).applyQuaternion(prev.copy(q).invert());
      old.copy(pos);prev.copy(q);
      if(dt>.2){dt=.016;velocity.set(0,0,0);dq.identity();}
      const scale=2*Math.sign(dq.w)/dt;
      const yaw=clamp(dq.y*scale,3), pitch=clamp(dq.x*scale,2), roll=clamp(dq.z*scale,2);
      const vx=clamp(velocity.x/dt,.55),vz=clamp(velocity.z/dt,.45);
      const n=Math.ceil(dt*120), h=dt/n;
      for(let step=0;step<n;step++){
        t+=h;
        for(let j=0;j<13;j++){
          const k=j-6, face=Math.abs(k)===6, front=Math.cos((5-Math.min(5,Math.abs(k)))*Math.PI/5);
          for(let i=0;i<5;i++){
            const {a,v,bone}=chains[j][i], parent=chains[j][i-1];
            const w=17-i*1.5-(face?2:0),gain=(face?1.5:1)*[.009,.019,.027,.028,.018][i];
            const p=t*Math.PI/3-i*.28-.092*k-(face ? .22 : 0);
            const x=.43*Math.sin(2*p+.29*k)+.21*Math.cos(p)+clamp(.65*pitch-.26*k*yaw+3*vz,1.35);
            const y=.27*Math.cos(p)-.38*yaw;
            const z=Math.sin(p)+.39*Math.sin(2*p+.17*k)+.22*Math.cos(3*p)+clamp(-yaw*front-3*vx-.7*roll,1.55);
            for(let d=0;d<3;d++){
              let target=gain*(d===0?x:d===1?y:z);
              if(parent)target=.71*target+.29*parent.a[d];
              v[d]+=h*(w*w*(target-a[d])-1.47*w*v[d]);
              a[d]=clamp(a[d]+h*v[d],face ? .107 : .068);
            }
            if(step===n-1)bone.rotation.set(...a);
          }
        }
      }
    },
    detach(){root.removeFromParent();}
  };
}
