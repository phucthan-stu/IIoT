'use strict';
const controlPanel=el('section','card');
controlPanel.append(el('p','eyebrow','VẬN HÀNH LOCAL'),el('h2','','Điều khiển Motor C'));
const identity=el('p','meta'),loginForm=el('form','toolbar'),passwordInput=el('input');passwordInput.type='password';passwordInput.autocomplete='current-password';passwordInput.placeholder='Mật khẩu người vận hành';passwordInput.setAttribute('aria-label','Mật khẩu người vận hành');
const loginButton=el('button','','Đăng nhập vận hành');loginButton.type='submit';const logoutButton=el('button','','Đăng xuất');logoutButton.type='button';loginForm.append(passwordInput,loginButton,logoutButton);
const commandBar=el('div','toolbar'),commandStatus=el('p','meta');
controlPanel.append(identity,loginForm,el('p','note','F/R/S đi qua MQTT tới gateway C đang giữ COM3. “Đã gửi Serial” không xác nhận motor đã quay đúng; chưa có encoder. Nút Dừng là lệnh phần mềm, không phải dừng khẩn cấp phần cứng.'),commandBar,commandStatus);
document.querySelector('footer').before(controlPanel);
const controlIndex=sections.length;sections.push(['Điều khiển C',controlPanel]);const controlTab=el('button','','Điều khiển C');controlTab.type='button';controlTab.addEventListener('click',()=>showSection(controlIndex));buttons.push(controlTab);navigation.append(controlTab);controlPanel.hidden=true;
let role='viewer',csrf='',movingRequest=false;
const commandButtons=[];
async function sessionInfo(){try{const r=await fetch('/api/session',{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error();const data=await r.json();role=data.role;csrf=data.csrf;identity.textContent=role==='operator'?'Vai trò: người vận hành · Phiên tối đa 1 giờ':'Vai trò: người xem'+(data.configured?' · Đăng nhập để điều khiển và đổi ngưỡng':' · Chưa tạo mật khẩu vận hành; chạy operator_auth.py');}catch(e){role='viewer';identity.textContent='Không xác định phiên đăng nhập';}commandButtons.forEach(([button,command])=>button.disabled=role!=='operator'||(command!=='s'&&movingRequest));save.disabled=role!=='operator';logoutButton.hidden=role!=='operator';passwordInput.hidden=loginButton.hidden=role==='operator';}
async function post(path,data){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Settings-Token':csrf},body:JSON.stringify(data),signal:AbortSignal.timeout(6000)});if(!r.ok)throw Error('HTTP '+r.status);return r.json();}
loginForm.addEventListener('submit',async e=>{e.preventDefault();loginButton.disabled=true;try{await post('/api/login',{password:passwordInput.value});passwordInput.value='';await sessionInfo();commandStatus.textContent='Đã đăng nhập.';}catch(err){commandStatus.textContent='Chưa đăng nhập được: '+err.message;}finally{passwordInput.value='';loginButton.disabled=false;}});
logoutButton.addEventListener('click',async()=>{try{await post('/api/logout',{});await sessionInfo();commandStatus.textContent='Đã đăng xuất. Đăng xuất không gửi lệnh dừng motor.';}catch(e){commandStatus.textContent='Đăng xuất chưa được xác nhận: '+e.message;}});
const commandLabels={queued:'Đã gửi yêu cầu, chờ gateway xác nhận ghi Serial',sent:'Đã gửi Serial — cần quan sát phần cứng',rejected:'Bị từ chối: kiểm tra task 16/COM3 hoặc lệnh đang chờ',expired:'Lệnh hết hạn, không gửi',cancelled:'Lệnh bị hủy/thay thế',uncertain:'Ghi Serial lỗi, chưa xác định kết quả — không tự gửi lại',unknown:'Chưa xác định kết quả; kiểm tra task 16 và phần cứng'};
let newestId='';
async function sendCommand(command){
 const id=crypto.randomUUID().replaceAll('-','');newestId=id;if(command!=='s')movingRequest=true;commandButtons.forEach(([b,c])=>b.disabled=role!=='operator'||(c!=='s'&&movingRequest));
 try{let result=await post('/api/control',{id,command});if(newestId===id)commandStatus.textContent=command.toUpperCase()+': '+(commandLabels[result.state]||result.state);
 for(let i=0;result.state==='queued'&&i<8;i++){await new Promise(resolve=>setTimeout(resolve,300));result=await post('/api/control-status',{id});if(newestId===id)commandStatus.textContent=command.toUpperCase()+': '+(commandLabels[result.state]||result.state);}
 }catch(e){if(newestId===id)commandStatus.textContent='Chưa xác định kết quả: '+e.message+'. Không tự gửi lại lệnh.';}finally{movingRequest=false;await sessionInfo();}
}
for(const [cmd,label] of [['f','▶ Tiến'],['r','◀ Lùi'],['s','■ Dừng']]){const button=el('button',cmd==='s'?'stop-command':'',label);button.type='button';button.disabled=true;button.addEventListener('click',()=>sendCommand(cmd));commandButtons.push([button,cmd]);commandBar.append(button);}
sessionInfo();setInterval(sessionInfo,15000);
