# Mo demo trong VS Code

Mo file AAS-Demo.code-workspace bang VS Code (File > Open Workspace from File).
Cam ESP32 vao COM3, dong Serial Monitor Arduino neu dang mo.
Nhan Ctrl+Shift+B de chay task mac dinh "00 - Bat dau demo ABC".

Task chuan bi mo Docker Desktop neu Engine chua san sang (cho toi da 3 phut),
chay demo.py basyx va docker start motorc_mqtt-broker-1. Khong pull/build/recreate.
Sau do mo terminal rieng cho simulator A, B, sync Duong, C that va dashboard.
Sync da co cho nguon A/B san sang. Moi task chi cho mot instance trong workspace.
Khong chay dong thoi voi cac tien trinh da mo ben ngoai VS Code.

Mo http://127.0.0.1:8090/ de xem dashboard.
Trong terminal "16 - Motor C that - COM3 - F R S", nhap F/R/S roi Enter.
Task nay chi bat thu thap va cho nhap lenh; khong tu gui lenh quay motor.

Dung: xuat CSV truoc, nhap S + Enter trong terminal C va kiem tra motor dung,
sau do Ctrl+C trong terminal C va dashboard. Task 08 dung A/B/sync;
task 08 khong dung C that hay dashboard. Docker containers van chay.

Task 09-14 la nhanh C mo phong cu, khong can chay khi dung task 00.
Cau hinh hien hanh: motor 3 giay, DHT 6 giay; tre moi truong xu ly sau.

Ban giao Git: dua AAS-Demo.code-workspace, start_infra.ps1 va tai lieu nay
vao dot cap nhat cho Duong. Cac duong dan Python/nguon A-B/BaSyx hien tai
la duong dan tren may Admin; can cau hinh lai khi chuyen sang may khac.
Chua push Git. Da kiem tra cau truc task; can xac nhan khoi dong that tren may.
