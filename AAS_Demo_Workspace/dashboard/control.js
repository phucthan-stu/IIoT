'use strict';
const controlPanel=el('section','card');
controlPanel.append(el('p','eyebrow','VẬN HÀNH LOCAL'),el('h2','','Điều khiển Motor C'));
const identity=el('p','meta'),loginForm=el('form','toolbar'),passwordInput=el('input');passwordInput.type='password';passwordInput.autocomplete='current-password';passwordInput.placeholder='Mật khẩu người vận hành';passwordInput.setAttribute('aria-label','Mật khẩu người vận hành');
const loginButton=el('button','','Đăng nhập vận hành');loginButton.type='submit';const logoutButton=el('button','','Đăng xuất');logoutButton.type='button';loginForm.append(passwordInput,loginButton,logoutButton);
const commandBar=el('div','toolbar'),commandStatus=el('p','meta');
const modeNotice=el('p','note');
controlPanel.append(identity,loginForm,modeNotice,commandBar,commandStatus);
document.querySelector('footer').before(controlPanel);
const controlIndex=sections.length;sections.push(['Điều khiển C',controlPanel]);const controlTab=el('button','','Điều khiển C');controlTab.type='button';controlTab.addEventListener('click',()=>showSection(controlIndex));buttons.push(controlTab);navigation.append(controlTab);controlPanel.hidden=true;
let role='viewer',csrf='',movingRequest=false,controlMode='serial';
const commandButtons=[];
async function sessionInfo(){try{const r=await fetch('/api/session',{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error();const data=await r.json();role=data.role;csrf=data.csrf;controlMode=data.c_mode||'serial';
 controlPanel.querySelector('h2').textContent=controlMode==='sim'?'Điều khiển C · MÔ PHỎNG':'Điều khiển C · PHẦN CỨNG';
 modeNotice.textContent=controlMode==='sim'?'F/R/S chỉ tác động tới C mô phỏng. Không mở COM, không gửi lệnh tới ESP32.':'F/R/S qua MQTT tới gateway C rồi Serial tới ESP32. “Đã gửi Serial” chưa xác nhận chuyển động cơ khí. Dừng là lệnh phần mềm, không phải dừng khẩn cấp.';
 identity.textContent=role==='operator'?'Vai trò: người vận hành · Phiên tối đa 1 giờ':'Vai trò: người xem'+(data.configured?' · Đăng nhập để điều khiển và đổi ngưỡng':' · Chưa tạo mật khẩu vận hành; chạy operator_auth.py');}catch(e){role='viewer';identity.textContent='Không xác định phiên đăng nhập';}commandButtons.forEach(([button,command])=>button.disabled=role!=='operator'||(command!=='s'&&movingRequest));save.disabled=role!=='operator';logoutButton.hidden=role!=='operator';passwordInput.hidden=loginButton.hidden=role==='operator';}
async function post(path,data){const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json','X-Settings-Token':csrf},body:JSON.stringify(data),signal:AbortSignal.timeout(6000)});if(!r.ok)throw Error('HTTP '+r.status);return r.json();}
loginForm.addEventListener('submit',async e=>{e.preventDefault();loginButton.disabled=true;try{await post('/api/login',{password:passwordInput.value});passwordInput.value='';await sessionInfo();commandStatus.textContent='Đã đăng nhập.';}catch(err){commandStatus.textContent='Chưa đăng nhập được: '+err.message;}finally{passwordInput.value='';loginButton.disabled=false;}});
logoutButton.addEventListener('click',async()=>{try{await post('/api/logout',{});await sessionInfo();commandStatus.textContent='Đã đăng xuất. Đăng xuất không gửi lệnh dừng motor.';}catch(e){commandStatus.textContent='Đăng xuất chưa được xác nhận: '+e.message;}});
const commandLabels={queued:'Đã gửi yêu cầu, chờ gateway xử lý',sent:'Đã gửi Serial — cần quan sát phần cứng',rejected:'Bị từ chối: kiểm tra nguồn C đã chọn hoặc lệnh đang chờ',expired:'Lệnh hết hạn, không gửi',cancelled:'Lệnh bị hủy/thay thế',uncertain:'Xử lý lệnh lỗi, chưa xác định kết quả — không tự gửi lại',unknown:'Chưa xác định kết quả; kiểm tra gateway C đã chọn'};
function commandLabel(result){return result.state==='sent'&&(result.mode||controlMode)==='sim'?'Đã áp dụng vào nguồn C mô phỏng':commandLabels[result.state]||result.state;}
let newestId='';
async function sendCommand(command){
 const id=crypto.randomUUID().replaceAll('-','');newestId=id;if(command!=='s')movingRequest=true;commandButtons.forEach(([b,c])=>b.disabled=role!=='operator'||(c!=='s'&&movingRequest));
 try{let result=await post('/api/control',{id,command});if(newestId===id)commandStatus.textContent=command.toUpperCase()+': '+commandLabel(result);
 for(let i=0;result.state==='queued'&&i<8;i++){await new Promise(resolve=>setTimeout(resolve,300));result=await post('/api/control-status',{id});if(newestId===id)commandStatus.textContent=command.toUpperCase()+': '+commandLabel(result);}
 }catch(e){if(newestId===id)commandStatus.textContent='Chưa xác định kết quả: '+e.message+'. Không tự gửi lại lệnh.';}finally{movingRequest=false;await sessionInfo();}
}
for(const [cmd,label] of [['f','▶ Tiến'],['r','◀ Lùi'],['s','■ Dừng']]){const button=el('button',cmd==='s'?'stop-command':'',label);button.type='button';button.disabled=true;button.addEventListener('click',()=>sendCommand(cmd));commandButtons.push([button,cmd]);commandBar.append(button);}
sessionInfo();setInterval(sessionInfo,15000);
