'use strict';
const specs = {
 A: {title:'Motor A',source:'MÔ PHỎNG · MODBUS TCP',note:'Gateway chuẩn hóa dữ liệu; MQTT chuyển tới adapter để ghi và đối soát AAS. Độ mới dựa trên lần gateway đọc nguồn.',fields:[['MotorTemperature','Nhiệt độ motor','°C'],['MotorSpeed','Tốc độ','rpm'],['MotorCurrent','Dòng điện','A'],['OperatingState','Trạng thái mô phỏng','']]},
 B: {title:'Motor B',source:'MÔ PHỎNG · OPC UA',note:'Gateway đã đổi Kelvin sang °C. MQTT chuyển dữ liệu qua adapter để ghi và đối soát AAS.',fields:[['MotorTemperature','Nhiệt độ motor','°C'],['MotorSpeed','Tốc độ','rpm'],['MotorCurrent','Dòng điện','A'],['OperatingState','Trạng thái mô phỏng','']]},
 C: {title:'Motor C',source:'PHẦN CỨNG · ESP32-C3 / 28BYJ-48',note:'Bước đã phát là bộ đếm lệnh, không phải vị trí đo. Trạng thái firmware không xác nhận chuyển động cơ khí.',fields:[['CommandedSteps','Bước đã phát','bước'],['RemainingSteps','Bước còn phải phát','bước'],['ControllerState','Trạng thái bộ điều khiển',''],['Direction','Hướng lệnh',''],['CoilsEnergized','Lệnh kích cuộn dây',''],['Sequence','Sequence motor','']]},
 DHT: {title:'Môi trường tại C',source:'PHẦN CỨNG · DHT11',note:'Nhiệt độ không khí, không phải nhiệt độ cuộn dây motor. Khi đọc lỗi, AAS giữ mẫu tốt cuối.',fields:[['AmbientTemperatureC','Nhiệt độ môi trường','°C'],['RelativeHumidityPct','Độ ẩm tương đối','%RH'],['LatestAttemptValid','Lần đọc mới nhất hợp lệ',''],['Sequence','Sequence cảm biến','']]}
};
const labels={fresh:'Mẫu còn hạn · fresh',stale:'Dữ liệu cũ · stale',error:'Lỗi đọc cảm biến',waiting:'Chưa có mẫu',unknown:'Chưa xác định độ mới',unavailable:'Không đọc được API'};
const bools = new Set(['OperatingState','CoilsEnergized','LatestAttemptValid']);
function el(tag, cls, text){const n=document.createElement(tag);if(cls)n.className=cls;if(text!==undefined)n.textContent=text;return n;}
function time(value){if(!value)return '—';const d=new Date(value);return Number.isNaN(d.valueOf())?'Không hợp lệ':d.toLocaleString('vi-VN');}
function valueText(key,value){if(value===undefined||value===null)return '—';if(bools.has(key)){if(value===true||value==='true')return key==='OperatingState'?'Đang chạy (mô phỏng)':'Có';if(value===false||value==='false')return key==='OperatingState'?'Dừng (mô phỏng)':'Không';return 'Không hợp lệ';}return String(value);}
function render(items){const cards=document.getElementById('cards');cards.replaceChildren();for(const [key,spec] of Object.entries(specs)){
 const item=items[key]||{ok:false,values:{},quality:{state:'unavailable'}},v=item.values||{},state=item.quality.state;
 const card=el('section','card');card.append(el('p','eyebrow',spec.source),el('h2','',spec.title),el('span','badge '+state,labels[state]||labels.unknown));
 const metrics=el('div','metrics');for(const [name,label,unit] of spec.fields){const row=el('div','metric');const placeholder=(key==='C'||key==='DHT') && !(v.HasSample===true||v.HasSample==='true');const text=(!item.ok||placeholder)?'—':valueText(name,v[name]);row.append(el('span','label',label),el('strong','',text+(text==='—'?'':unit?' '+unit:'')));metrics.append(row);}card.append(metrics);
 if(item.ok && (key==='C'||key==='DHT')){card.append(el('p','meta','LastReceivedAt: '+time(v.LastReceivedAt)),el('p','meta','Tuổi từ lúc nhận: '+(item.quality.age_seconds===null?'không xác định':item.quality.age_seconds.toFixed(1)+' s')+' · Ngưỡng: '+(v.StaleAfterSeconds??'—')+' s'),el('p','meta','Cờ lưu trong AAS: '+(v.Freshness??'—')));}
 if(!item.ok)card.append(el('p','error-text',item.error||'Chưa nhận được phản hồi từ dashboard local.'));
 card.append(el('p','note',spec.note));const details=el('details');details.append(el('summary','','Định danh AAS & lần đọc'));details.append(el('p','meta',item.submodel_id||'Chưa đọc'),el('p','meta','Đọc API: '+time(item.read_at)));card.append(details);cards.append(card);
}}
let busy=false;let lastSuccess=0;
async function refresh(){if(busy)return;busy=true;document.getElementById('refresh').disabled=true;try{
 const response=await fetch('/api/snapshot',{cache:'no-store',signal:AbortSignal.timeout(10000)});if(!response.ok)throw Error('HTTP '+response.status);const data=await response.json();render(data.items);lastSuccess=Date.now();const count=Object.values(data.items).filter(x=>x.ok).length;
 if(data.storage?.error)document.getElementById('connection').title='Lỗi lưu lịch sử: '+data.storage.error;else document.getElementById('connection').title='';
 document.getElementById('connection').textContent=(data.transport==='mqtt'?'MQTT · AAS đã đối soát: ':'API BaSyx: ')+`${count}/4 nguồn · ${data.base_url}`;
 document.getElementById('read-time').textContent=(data.storage?.error?'LỖI LƯU LỊCH SỬ: '+data.storage.error+' · ':'')+'Lần quan sát: '+time(data.read_at)+' · Giao diện đọc bộ đệm mỗi 0,5 giây';
 }catch(error){render({});document.getElementById('connection').textContent='Mất kết nối dashboard / API';document.getElementById('read-time').textContent='Lần phản hồi trước: '+(lastSuccess?time(lastSuccess):'chưa có')+' · '+error.message;
 }finally{busy=false;document.getElementById('refresh').disabled=false;}}
document.getElementById('refresh').addEventListener('click',refresh);
async function poll(){await refresh();setTimeout(poll,500);}render({});poll();

const historyPanel=el('section','card history-panel');
historyPanel.append(el('h2','','Lịch sử môi trường tại C'));
historyPanel.append(el('p','note','Lịch sử lưu trên máy qua các lần khởi động. Biểu đồ hiển thị tối đa 1.200 dòng mới nhất trong khoảng chọn; CSV xuất tối đa 100.000 dòng còn lưu. Đây là dữ liệu dashboard quan sát, không phải toàn bộ mẫu cảm biến.'));
const exportLink=el('a','export-link','Xuất CSV');exportLink.href='/history.csv';historyPanel.append(exportLink);
const rangeSelect=el('select');rangeSelect.setAttribute('aria-label','Khoảng thời gian');
for(const [v,t] of [['1','1 giờ'],['6','6 giờ'],['24','24 giờ'],['168','7 ngày'],['0','Toàn bộ còn lưu']]){const o=el('option','',t);o.value=v;rangeSelect.append(o);}historyPanel.append(rangeSelect);
const eventPanel=el('section','card');eventPanel.append(el('h2','','Nhật ký trạng thái'));const eventList=el('div');eventPanel.append(el('p','note','Thời điểm là lúc dashboard quan sát. Chế độ MQTT theo dõi độ mới nguồn; dữ liệu HTTP cũ chỉ xác nhận khả năng đọc API.'),eventList);historyPanel.after(eventPanel);
const chartBox=el('div','grid');historyPanel.append(chartBox);
const historyStatus=el('p','meta');historyPanel.append(historyStatus);
document.getElementById('cards').after(historyPanel,eventPanel);
function svgNode(tag,attrs){const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));return n;}
function drawHistory(rows,field,title,color){
 const box=el('div','history-chart');box.append(el('h3','',title));
 const valid=rows.filter(r=>r.quality==='fresh' && Number.isFinite(r[field]) && Number.isFinite(Date.parse(r.observed_at)));
 if(!valid.length){box.append(el('p','meta','Chưa có mẫu còn hạn để vẽ.'));return box;}
 const start=Date.parse(rows[0].observed_at),end=Math.max(start+1000,Date.parse(rows[rows.length-1].observed_at));
 const values=valid.map(r=>r[field]),low=Math.min(...values)-.5,high=Math.max(...values)+.5;
 const svg=svgNode('svg',{viewBox:'0 0 500 180',role:'img','aria-label':title});
 const x=r=>40+440*(Date.parse(r.observed_at)-start)/(end-start),y=r=>145-120*(r[field]-low)/(high-low);
 svg.append(svgNode('path',{d:'M40 20V145H480',stroke:'#b8c6ce',fill:'none'}));
 for(const [v,yy] of [[high,25],[low,145]]){const label=svgNode('text',{x:0,y:yy,'font-size':11,fill:'#526675'});label.textContent=v.toFixed(1);svg.append(label);}
 let previous=null;
 for(const row of rows){
  if(row.quality!=='fresh'||!Number.isFinite(row[field])){previous=null;continue;}
  if(previous && previous.session===row.session && Date.parse(row.observed_at)-Date.parse(previous.observed_at)<=6000){svg.append(svgNode('line',{x1:x(previous),y1:y(previous),x2:x(row),y2:y(row),stroke:color,'stroke-width':2}));}
  svg.append(svgNode('circle',{cx:x(row),cy:y(row),r:2,fill:color}));previous=row;
 }
 box.append(svg,el('p','meta',time(rows[0].observed_at)+' → '+time(rows[rows.length-1].observed_at)));return box;
}
async function loadHistory(){
 exportLink.href='/history.csv?hours='+rangeSelect.value;
 try{const response=await fetch('/api/history?hours='+rangeSelect.value,{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!response.ok)throw Error('HTTP '+response.status);const rows=await response.json();chartBox.replaceChildren(drawHistory(rows,'temperature_c','Nhiệt độ không khí (°C)','#166d83'),drawHistory(rows,'humidity_pct','Độ ẩm (%RH)','#91651b'));historyStatus.textContent=rows.length+' bản ghi · Trục thời gian: lúc dashboard quan sát';}
 catch(error){historyStatus.textContent='Không đọc được lịch sử: '+error.message;}
 finally{setTimeout(loadHistory,5000);}
 try{const r=await fetch('/api/events?hours='+rangeSelect.value,{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('HTTP '+r.status);const events=await r.json();eventList.replaceChildren(...events.reverse().slice(0,50).map(e=>el('p','meta',time(e.observed_at)+' · '+e.device+' · '+(e.previous||'Bắt đầu quan sát')+' → '+e.state)));if(!events.length)eventList.append(el('p','meta','Chưa có sự kiện trong khoảng chọn.'));}catch(e){eventList.textContent='Không đọc được nhật ký: '+e.message;}
}rangeSelect.addEventListener('change',()=>{exportLink.href='/history.csv?hours='+rangeSelect.value;historyStatus.textContent='Đang áp dụng bộ lọc, cập nhật trong 5 giây…';});loadHistory();
