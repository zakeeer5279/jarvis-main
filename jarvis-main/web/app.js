const connection=document.getElementById("connection");
connection.textContent="PUBLIC DASHBOARD ONLINE • DESKTOP AGENT OFFLINE";
const clock=document.getElementById("clock");
function tick(){clock.textContent=new Date().toLocaleTimeString("en-IN",{hour12:false});}
tick();setInterval(tick,1000);
