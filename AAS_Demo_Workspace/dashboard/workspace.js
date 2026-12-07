'use strict';
// Local monitoring workspace; controls here only change observation thresholds.
const main=document.querySelector('main');
const navigation=el('nav','navigation');navigation.setAttribute('aria-label','Các mục giám sát');
document.querySelector('.connection').before(navigation);
const overview=document.createElement('div');document.getElementById('cards').before(overview);overview.append(document.getElementById('cards'));
const devices=el('section','card');
devices.append(el('p','eyebrow','HỒ SƠ THIẾT BỊ'),el('h2','','Lịch sử & phân tích'));
const toolbar=el('div','toolbar');const deviceSelect=el('select'),periodSelect=el('select'),metricSelect=el('select');
for(const [value,title] of [['A','Motor A · Mô phỏng'],['B','Motor B · Mô phỏng'],['C','Motor C · Phần cứng'],['DHT','Môi trường DHT11']]){const o=el('option','',title);o.value=value;deviceSelect.append(o);}
for(const [value,title] of [['1','1 giờ'],['6','6 giờ'],['24','24 giờ'],['168','7 ngày'],['0','Toàn bộ còn lưu']]){const o=el('option','',title);o.value=value;periodSelect.append(o);}
deviceSelect.setAttribute('aria-label','Thiết bị');periodSelect.setAttribute('aria-label','Khoảng thời gian');metricSelect.setAttribute('aria-label','Thông số');
const download=el('a','export-link','Tải CSV thiết bị');toolbar.append(deviceSelect,periodSelect,metricSelect,download);devices.append(toolbar);
const deviceNote=el('p','note'),statistics=el('div','summary-grid'),deviceChart=el('div'),deviceStatus=el('p','meta');devices.append(deviceNote,statistics,deviceChart,deviceStatus);
const fields={A:[['MotorTemperature','Nhiệt độ (°C)'],['MotorSpeed','Tốc độ (rpm)'],['MotorCurrent','Dòng điện (A)']],B:[['MotorTemperature','Nhiệt độ (°C)'],['MotorSpeed','Tốc độ (rpm)'],['MotorCurrent','Dòng điện (A)']],C:[['CommandedSteps','Số bước lệnh đã phát'],['RemainingSteps','Số bước còn phải phát']],DHT:[['AmbientTemperatureC','Nhiệt độ không khí (°C)'],['RelativeHumidityPct','Độ ẩm (%RH)']]};
let deviceBusy=false;
function updateCMode(mode){
 deviceSelect.options[2].textContent=mode==='sim'?'Motor C · Mô phỏng':'Motor C · Phần cứng';
 deviceSelect.options[3].textContent=mode==='sim'?'Môi trường C · Giả lập':'Môi trường DHT11 · Phần cứng';
}
function chooseMetric(){metricSelect.replaceChildren();for(const [v,t] of fields[deviceSelect.value]){const o=el('option','',t);o.value=v;metricSelect.append(o);}}
async function loadDevice(){
 if(deviceBusy)return;deviceBusy=true;
 const device=deviceSelect.value,metric=metricSelect.value,query='?device='+device+'&hours='+periodSelect.value;
 download.href='/device.csv'+query;
 deviceNote.textContent=['A','B'].includes(device)?'Dữ liệu mô phỏng qua MQTT đã đối soát AAS. Thống kê dùng mẫu fresh; bản ghi HTTP cũ mang nhãn api_available chưa xác nhận độ mới nguồn. Đây không phải số đo thiết bị thật.':'Chỉ dùng quan sát fresh cho biểu đồ và thống kê. Dữ liệu cũ vẫn có trong CSV kèm nhãn chất lượng. Số bước C là lệnh phát, không phải vị trí đo.';
 try{const r=await fetch('/api/device-history'+query,{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('HTTP '+r.status);const rows=await r.json();if(device!==deviceSelect.value||metric!==metricSelect.value)return;
 const values=rows.filter(x=>(x.quality==='fresh'||(['A','B'].includes(device)&&x.quality==='api_available'))).map(x=>x.values[metric]===null||x.values[metric]===undefined?NaN:Number(x.values[metric])).filter(Number.isFinite);
 statistics.replaceChildren();for(const [label,value] of [['Quan sát dùng thống kê',values.length],['Nhỏ nhất',values.length?Math.min(...values).toFixed(2):'—'],['Trung bình',values.length?(values.reduce((a,b)=>a+b,0)/values.length).toFixed(2):'—'],['Lớn nhất',values.length?Math.max(...values).toFixed(2):'—']]){const card=el('div','stat');card.append(el('span','label',label),el('strong','',value));statistics.append(card);}
 const plot=rows.map(x=>({observed_at:x.observed_at,session:x.values.BridgeRunId||device,quality:x.quality==='api_available'?'fresh':x.quality,value:x.values[metric]===undefined||x.values[metric]===null?null:Number(x.values[metric])}));
 deviceChart.replaceChildren(drawHistory(plot,'value',metricSelect.selectedOptions[0].textContent,'#247c96'));
 deviceStatus.textContent=rows.length+' quan sát mới nhất trong khoảng chọn (tối đa 1.200). Thống kê tính trên phần đang hiển thị, không phải trung bình theo thời gian. CSV có thể chứa nhiều dòng hơn.';
 }catch(e){deviceStatus.textContent='Không tải được: '+e.message;deviceChart.replaceChildren();statistics.replaceChildren();}finally{deviceBusy=false;}
}
chooseMetric();deviceSelect.addEventListener('change',()=>{chooseMetric();loadDevice();});periodSelect.addEventListener('change',loadDevice);metricSelect.addEventListener('change',loadDevice);
const alarms=el('section','card');alarms.append(el('p','eyebrow','GIÁM SÁT MÔI TRƯỜNG'),el('h2','','Cảnh báo & ngưỡng'));
alarms.append(el('p','note','Ngưỡng do người vận hành chọn để minh họa giám sát; không phải ngưỡng bảo vệ motor. Mẫu DHT cũ/lỗi chuyển sang chưa xác định, không tự coi là hết cảnh báo. Để trống để tắt ngưỡng.'));
const form=el('form','toolbar');const temp=el('input'),humidity=el('input');
for(const [input,label,max] of [[temp,'Nhiệt độ cao (°C)',50],[humidity,'Độ ẩm cao (%RH)',100]]){input.type='number';input.min='0';input.max=String(max);input.step='0.1';const wrapper=el('label','');wrapper.append(el('span','label',label),input);form.append(wrapper);}
const save=el('button','','Lưu ngưỡng');save.type='submit';form.append(save);const alarmStatus=el('p','meta'),alarmCards=el('div','summary-grid'),alarmEvents=el('div');alarms.append(form,alarmStatus,alarmCards,el('h3','','Lịch sử cảnh báo'),alarmEvents);
let settingsToken='',formLoaded=false,alarmBusy=false;
const alarmLabels={disabled:'Chưa bật ngưỡng',unknown:'Chưa xác định',high:'Vượt ngưỡng',normal:'Trong ngưỡng'};
async function loadAlarms(){if(alarmBusy)return;alarmBusy=true;try{const r=await fetch('/api/alerts',{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('HTTP '+r.status);const data=await r.json();settingsToken=data.settings_token;
 if(!formLoaded){temp.value=data.current.thresholds.temperature_c??'';humidity.value=data.current.thresholds.humidity_pct??'';formLoaded=true;}
 alarmCards.replaceChildren();for(const [field,title] of [['temperature_c','Nhiệt độ'],['humidity_pct','Độ ẩm']]){const state=data.current.states[field]||'unknown';const card=el('div','stat '+(state==='high'?'alarm-high':''));card.append(el('span','label',title),el('strong','',alarmLabels[state]),el('span','meta','Ngưỡng: '+(data.current.thresholds[field]??'chưa đặt')));alarmCards.append(card);}
 alarmEvents.replaceChildren(...data.events.slice(-30).reverse().map(e=>el('p','event-row',time(e.observed_at)+' · '+(e.field==='temperature_c'?'Nhiệt độ':'Độ ẩm')+' · '+alarmLabels[e.state]+(e.value===null?'':' · '+e.value)+' · Ngưỡng: '+(e.threshold??'tắt'))));
 }catch(e){alarmStatus.textContent='Không tải được cảnh báo: '+e.message;}finally{alarmBusy=false;}}
form.addEventListener('submit',async e=>{e.preventDefault();save.disabled=true;try{const r=await fetch('/api/thresholds',{method:'POST',headers:{'Content-Type':'application/json','X-Settings-Token':settingsToken},body:JSON.stringify({temperature_c:temp.value===''?null:Number(temp.value),humidity_pct:humidity.value===''?null:Number(humidity.value)})});if(!r.ok)throw Error('HTTP '+r.status);alarmStatus.textContent='Đã lưu. Trạng thái cập nhật theo lần quan sát kế tiếp.';await loadAlarms();}catch(err){alarmStatus.textContent='Chưa lưu được: '+err.message;}finally{save.disabled=false;}});
document.querySelector('footer').before(devices,alarms);
const sections=[['Tổng quan',overview],['Thiết bị & báo cáo',devices],['Cảnh báo',alarms],['Lịch sử DHT',historyPanel],['Nhật ký',eventPanel]];
const buttons=[];function showSection(index){sections.forEach(([,panel],i)=>{panel.hidden=i!==index;buttons[i].setAttribute('aria-selected',String(i===index));});if(index===1)loadDevice();if(index===2)loadAlarms();}
sections.forEach(([label],i)=>{const b=el('button','',label);b.type='button';b.addEventListener('click',()=>showSection(i));buttons.push(b);navigation.append(b);});
showSection(0);loadAlarms();setInterval(()=>{if(!devices.hidden)loadDevice();if(!alarms.hidden)loadAlarms();},5000);
