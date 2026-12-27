/* LIVE view: everything here comes from the Bugython API. The token stays in memory. */
var L = L || {token:null, me:null, data:null, note:""};
function liveApi(path, body){
  return fetch(path,{method:body?"POST":"GET",headers:L.token?{Authorization:"Bearer "+L.token}:{},body:body?JSON.stringify(body):undefined})
    .then(function(r){return r.json().then(function(j){if(!r.ok)throw new Error(j.error||("HTTP "+r.status));return j})});
}
function liveRun(promise){return promise.catch(function(e){L.note=e.message}).then(render)}
function liveLoad(){
  return Promise.all(["/me","/challenges","/submissions","/leaderboard"].map(function(p){return liveApi(p)}))
    .then(function(r){L.me=r[0];L.data={challenges:r[1],submissions:r[2],leaderboard:r[3]}});
}
function liveField(label,type){
  var input=h("input",{type:type,"aria-label":label,placeholder:label});
  return input;
}
function liveList(title,rows,empty){
  var box=h("section",{style:"margin:16px 0"},h("h3",null,title));
  if(!rows.length)box.appendChild(h("p",null,empty));
  rows.forEach(function(r){box.appendChild(r)});
  return box;
}
function viewLive(){
  var root=h("div",{style:"padding:16px"},h("h2",null,"Live backend"),h("p",{role:"status"},L.note));
  if(!L.token){
    var email=liveField("Email","email"),pass=liveField("Password","password");
    var form=h("form",{onsubmit:function(e){e.preventDefault();L.note="";
      liveRun(liveApi("/login",{email:email.value,password:pass.value}).then(function(o){
        if(!o.token)throw new Error("This account uses multi-factor sign-in. Use the main app at /.");
        L.token=o.token;return liveLoad()}))}},email," ",pass," ",h("button",{type:"submit"},"Sign in"));
    root.appendChild(form);return root;
  }
  var d=L.data||{challenges:[],submissions:[],leaderboard:[]};
  root.appendChild(h("p",null,"Signed in as "+L.me.email+" ("+L.me.role+") "));
  root.appendChild(h("button",{onclick:function(){liveRun(liveApi("/logout",{}).then(function(){L.token=L.me=L.data=null;L.note="Signed out"}))}},"Sign out"));
  root.appendChild(liveList("Challenges",d.challenges.map(function(c){
    var row=h("p",null,c.title+" · "+c.scope+" · "+c.status+" ");
    if(L.me.role==="hunter")row.appendChild(h("button",{onclick:function(){liveRun(liveApi("/join",{challenge_id:c.id}).then(function(){L.note="Joined "+c.id}))}},"Join"));
    return row}),"No challenges yet."));
  root.appendChild(liveList("Reports",d.submissions.map(function(s){
    return h("p",null,"#"+s.id+" "+s.title+" · "+s.status+" · CVSS "+s.score+" ",
      h("button",{onclick:function(){liveRun(liveApi("/verify",{receipt:JSON.parse(s.receipt)}).then(function(o){L.note="Receipt #"+s.id+(o.verified?": signature valid":": signature INVALID")}))}},"Verify receipt"))}),"No reports yet."));
  root.appendChild(liveList("Leaderboard",d.leaderboard.map(function(r){return h("p",null,r.email+" · "+r.points+" points")}),"No validated reports yet."));
  root.appendChild(h("p",null,h("a",{href:"/"},"Submit reports and manage work in the main app")));
  return root;
}
