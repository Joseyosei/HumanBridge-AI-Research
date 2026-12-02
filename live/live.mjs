const $=id=>document.getElementById(id);
let room=null, timer=null, timeout=null, deadline=0, epoch=0, ready=false, muted=false, busy=false;
let unavailableReason="This site has no connected API or GPU worker.";
const LK=window.LivekitClient;
function state(title,detail){$("state").textContent=title;$("detail").textContent=detail;}
function controls(){ $("start").disabled=busy||!!room||!$("adult").checked||!$("consent").checked; $("mute").disabled=!room||busy;$("hear").disabled=!room;$("end").disabled=!room&&!busy;}
for(const id of ["adult","consent"])$(id).onchange=controls;
async function status(){
  try {
    const res = await fetch("/api/status", {cache:"no-store"});
    if (!res.ok) throw Error();
    const data = await res.json();
    if (!data.configured) {
      ready = false;
      unavailableReason = "The live API is not configured.";
      $("availability").textContent = "Not configured. Follow the live setup guide; no demo video will be substituted.";
    } else if (!LK) {
      ready = false;
      unavailableReason = "The LiveKit browser client has not loaded.";
      $("availability").textContent = unavailableReason;
    } else if (!navigator.mediaDevices) {
      ready = false;
      unavailableReason = "This browser does not provide microphone access.";
      $("availability").textContent = unavailableReason;
    } else {
      ready = true;
      unavailableReason = "";
      $("availability").textContent = "Configured. Live model availability is checked when you connect.";
    }
  } catch {
    ready = false;
    unavailableReason = "This site has no connected API or GPU worker.";
    $("availability").textContent = "Live backend unavailable. " + unavailableReason;
  }
  controls();
}
function clearMedia(){for(const n of document.querySelectorAll("#video video,#audio audio")){n.srcObject=null;n.remove()}$("placeholder").hidden=false;}
function finish(title="Call ended",detail="You can return to the activity recommender."){epoch++;clearInterval(timer);clearTimeout(timeout);const old=room;room=null;busy=false;muted=false;old?.disconnect();clearMedia();$("clock").textContent="03:00";$("mute").textContent="Mute microphone";state(title,detail);controls()}
function tick(){const s=Math.max(0,Math.ceil((deadline-Date.now())/1000));$("clock").textContent=String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0");if(s===0)finish("Session limit reached","The demonstration has ended.")}
$("join").onsubmit=async e=>{e.preventDefault();if(busy||room||!$("adult").checked||!$("consent").checked)return;if(!ready){state("Live backend unavailable","Your consent choices are active. "+unavailableReason+" No call was started.");return}busy=true;const gen=++epoch;controls();state("Connecting","Requesting a private research room.");try{
const response=await fetch("/api/join",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({consent:$("consent").checked,adult:$("adult").checked}),signal:AbortSignal.timeout(12000)});const data=await response.json();if(gen!==epoch)return;if(!response.ok)throw Error(typeof data.detail==="string"?data.detail:"Session request failed.");
const r=new LK.Room({adaptiveStream:true,dynacast:true});room=r;
const isAvatar=p=>p.identity==="tavus-avatar-agent"||Boolean(p.attributes?.["lk.publish_on_behalf"]);
r.on(LK.RoomEvent.TrackSubscribed,(track,pub,p)=>{if(gen!==epoch||!isAvatar(p))return;if(track.kind===LK.Track.Kind.Video){for(const v of $("video").querySelectorAll("video"))v.remove();const element=track.attach();element.playsInline=true;element.autoplay=true;$("video").append(element);$("placeholder").hidden=true;clearTimeout(timeout);}else if(track.kind===LK.Track.Kind.Audio){const element=track.attach();$("audio").append(element);}});
r.on(LK.RoomEvent.TrackUnsubscribed,track=>{for(const node of track.detach())node.remove();if(gen===epoch&&track.kind===LK.Track.Kind.Video&&!$("video").querySelector("video")){finish("Video stream disconnected","Call stopped; no simulated avatar shown.");}});
r.on(LK.RoomEvent.Disconnected,()=>{if(gen===epoch)finish("Connection closed","Live provider disconnected.")});
timeout=setTimeout(()=>{if(gen===epoch&&!$("video").querySelector("video"))finish("Avatar unavailable","Check worker, model server and provider credentials.")},65000);
await r.connect(data.url,data.token);if(gen!==epoch){await r.disconnect();return}
await r.localParticipant.setMicrophoneEnabled(true,{echoCancellation:true,noiseSuppression:true});if(gen!==epoch){await r.disconnect();return}
busy=false;deadline=Date.now()+Math.min(180,data.maxSeconds)*1000;timer=setInterval(tick,1000);tick();state("Waiting for live video","The microphone is on. The avatar will appear when the provider publishes a real stream.");controls();
}catch(err){if(gen===epoch)finish("Unable to connect",err.message||"Check model and microphone configuration.")}};
$("mute").onclick=async()=>{const r=room;if(!r)return;try{await r.localParticipant.setMicrophoneEnabled(muted);if(r!==room)return;muted=!muted;$("mute").textContent=muted?"Unmute microphone":"Mute microphone";}catch{finish("Microphone unavailable","Call ended safely.")}};
$("hear").onclick=()=>room?.startAudio().catch(()=>state("Sound blocked","Check browser sound permissions."));
$("end").onclick=()=>finish();window.addEventListener("pagehide",()=>finish());status();
