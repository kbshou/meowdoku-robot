# 自主遊戲小手臂 — 技術手冊

**Meowdoku Autonomous Gaming Robotic Arm**  
大葉大學｜電機工程學系｜嵌入式系統期末專題・第二組  
版本：GitHub 整理版（依原專題單擊整合程式與校正資料整理）

## 一、專題目的

本系統以手機上的 Meowdoku 益智遊戲作為自主操作驗證平台。透過固定式 USB 攝影機感知棋盤，利用影像辨識建立顏色區域矩陣，再由本機 Python 程式依遊戲規則找出答案，最後將棋盤位置轉換為機械手臂可使用的 XYZ 座標。在原始設備上經人工確認後，可選擇讓 DOBOT Magician 操作觸控筆。

**設計原則：**先驗證感知與邏輯，再驗證實體定位與安全動作。AI 用於開發輔助及除錯，本系統執行時不需要連線至大型語言模型。

## 二、環境與檔案準備

### 2.1 硬體與軟體

| 項目 | 說明 |
| --- | --- |
| 主機 | Windows 電腦（原專題使用 VS Code） |
| 開發語言 | Python 3.12 64-bit（原專題使用 3.12.10） |
| 影像套件 | OpenCV（opencv-python）、NumPy |
| 攝影機 | USB 外接相機，固定於棋盤上方，不隨手臂移動 |
| 機械手臂 | 第一代 DOBOT Magician |
| 操作末端 | 自製電容式觸控筆；手機與手臂基座固定 |
| 原廠軟體 | DobotStudio：手動控制、讀取座標與確認 HOME |
| 控制函式庫 | 相容第一代 Magician 的 Windows 64-bit SDK、DobotDllType.py 與依賴 DLL |

### 2.2 資料夾結構

```text
meowdoku-robot/
├── README.md
├── main.py
├── meowdoku_solver.py
├── robot_calibration.py
├── robot_calibration.json
├── demo.py
├── requirements.txt
├── .gitignore
├── tests/
│   └── test_core.py
└── docs/
    ├── TECHNICAL_MANUAL.md
    └── TEST_RECORD.md

本機另外準備（不提交 GitHub）：
├── DobotDllType.py
├── DobotDll.dll
├── 相容 SDK 所需依賴 DLL
└── output/                 # 執行後產生
```

### 2.3 安裝步驟

1. 解壓縮專案，使用 VS Code 的「開啟資料夾」選擇包含 main.py 的資料夾。
2. 開啟 PowerShell 終端機，確認 Python 版本及位元：

   ```powershell
   py -3.12 --version
   py -3.12 -c "import struct; print(struct.calcsize('P') * 8)"
   ```

   64-bit SDK 的 Python 位元應為 64。

3. 安裝主程式需要的 Python 套件：

   ```powershell
   py -3.12 -m pip install -r requirements.txt
   ```

4. 先跑離線範例與核心測試：

   ```powershell
   py -3.12 demo.py
   py -3.12 -m unittest discover -s tests -v
   ```

   離線範例不需要攝影機、OpenCV、NUMPY 或 DOBOT SDK。預期會輸出一組合乎規則的 4×4 示範答案及 XYZ 值，並顯示沒有傳送任何手臂指令。單元測試應顯示 OK。

5. 若需要實機功能，使用組員原有、相容第一代 Magician 且具合法使用權限的 64-bit Python SDK。將 DobotDllType.py、DobotDll.dll 及該 SDK 所需依賴檔放在 main.py 同一層。原專題使用的 SDK 套件包括 Qt 與 Microsoft Visual C++ 執行階段相依 DLL；實際依賴以該 SDK 隨附檔案為準。不可混用不相容型號或 32-bit DLL。
6. 本版本沒有上傳原廠 SDK 或第三方 DLL，原因是其重新散布授權尚未確認。掃描與解題模式不需要 SDK。

**SDK 與 DLL 的角色：**SDK 為軟體開發工具組，DobotDllType.py 是 Python 呼叫介面，DobotDll.dll 是原廠動態連結程式庫。DobotStudio 並不是 Python 控制時必須持續執行的軟體；它主要用於連線測試、手動控制與校正。使用 Python 實機控制前，須釋放 DobotStudio 占用的序列連線。

## 三、系統架構與資料流

```mermaid
flowchart TD
    A[手機棋盤] --> B[USB 相機]
    B --> C[裁切 ROI 與 N×N 分割]
    C --> D[中央 LAB 顏色取樣]
    D --> E[BFS 建立 regions 矩陣]
    E --> F[人工驗證區域]
    F --> G[回溯演算法求解]
    G --> H[規則與既有貓咪檢查]
    H --> I[人工驗證答案]
    I --> J[四角校正與 XYZ 內插]
    J --> K[solution.json 與 robot_targets.csv]
    K --> L[預設：預覽完成]
    K --> M[實機模式：人工確認與 SDK 控制]
    M --> N[觸控操作與 HOME 返回]
```

主程式 main.py 負責整合流程。meowdoku_solver.py 只處理規則與答案；robot_calibration.py 負責校正與座標換算，因而可在不連線機械手臂的情況下單獨測試。

## 四、核心技術

### 4.1 影像擷取與格子分割

程式以 OpenCV 的 VideoCapture 讀取 Windows 相機，預設索引為 1，使用 DirectShow 後端。畫面中心產生綠色 N×N 定位框；取短邊的 80% 作為正方形掃描範圍，再調整至可整除 N。

按空白鍵時裁切原始畫面（不含定位格線），並平均分割為 N×N 格。因此 8、9、10 階分別產生 64、81、100 個格子影像。每次掃描前會清除 output/ 內上一局的同名輸出檔；若需保存實驗紀錄，請先備份。

### 4.2 LAB 顏色辨識與 BFS

1. 將棋盤縮放為 N×80 像素的正方形影像。
2. 將 BGR 色彩轉為 OpenCV 的 LAB 表示。
3. 取每格中央區域（四邊各略去 30%），計算像素 LAB 中位數，減少邊線與局部反光干擾。
4. 使用 LAB 向量歐氏距離比較上下左右相鄰格，程式採用閾值 COLOR_THRESHOLD = 24.0。
5. BFS（廣度優先搜尋）從未標記格開始，將距離不超過閾值的四方向相鄰格合併為同一區域。
6. 若區域總數不等於 N，程式停止。即使數量正確，也需人工確認每一格區域編號。

注意：24.0 是原程式的設定值，不是所有相機與光照條件的通用標準。螢幕反光、格線、不同顏色色差過小都可能造成誤分區。現階段不是以 AI 模型辨識貓咪圖案；既有貓咪位置仍需要手動輸入。

### 4.3 回溯演算法（Backtracking）

遊戲規則：

- 每一橫列恰好一隻貓。
- 每一直行恰好一隻貓。
- 每一顏色區域恰好一隻貓。
- 兩隻貓不得上下、左右、斜角相鄰。

程式逐列嘗試候選格，透過 used_columns 與 used_regions 排除重複欄及區域，並檢查與上一列貓咪的欄號差是否小於或等於 1。若當前分支無合法位置，取消上一個選擇，再嘗試其他候選。

solve_meowdoku(regions) 回傳所有合法答案；check_solution() 獨立檢查一組答案。主程式另將使用者輸入的既有貓咪作為篩選條件，若找不到解或存在多組解，即停止而不執行手臂。

**座標慣例：**程式內部 row、col 從 0 開始；使用者在終端機輸入位置及 CSV 的 row、col 從 1 開始。solution.json 的 cats 和 existing_cats 是 0-based，而 targets 中的 row、col 是 1-based。

### 4.4 四角 XYZ 校正與雙線性內插

將筆尖對準棋盤的四個外框角落，不是四個角落格子的中心。原專題的角點順序：

```text
A 左上                         B 右上
  ┌───────────────────────────┐
  │                           │
  │       N × N 棋盤          │
  │                           │
  └───────────────────────────┘
C 左下                         D 右下
```

原專題保留的實測設定（單位：mm；R 為末端旋轉角度紀錄）：

| 角點 | X | Y | Z |
| --- | ---: | ---: | ---: |
| A 左上 | 177.7872 | 32.5565 | -14.4574 |
| B 右上 | 178.4626 | -28.0433 | -14.4587 |
| C 左下 | 116.2714 | 31.4761 | -14.4563 |
| D 右下 | 114.0023 | -29.5557 | -14.4597 |

hover_z = -9.4500 mm，原檔 R = 8.9675；平均四角接觸 Z 約 -14.4580 mm，名義抬升差約 5 mm。數值顯示到小數點後四位，不表示實際定位精度達到該位數。本檔是過去原專題組員的紀錄，不是普遍適用的安全高度。

對零起算的 row、col，令：

- u = (col + 0.5) / N
- v = (row + 0.5) / N

中心座標是：

```text
P = (1-u)(1-v)A + u(1-v)B + (1-u)vC + uvD
```

在 X、Y、Z 三個分量分別套用公式後，即可使用相同棋盤外框計算不同尺寸的格子中心。若手機位置、外框大小、筆尖安裝高度或手臂基座位置改變，原校正檔不再成立。

原先的校正模組只支援 XY，GitHub 整理版已調整為 XYZ，並加入長度、數字有效性及懸停高度檢查。預覽可讀取新版有效 XYZ 設定；實機模式則保留原始校正的精確比對鎖定，因為 HOME 與中繼路徑仍是固定原始裝置資料。更換設備必須重新做整條路徑、可達範圍、筆尖接觸與異常停止驗證，不能只複製校正檔或解除檢查。

## 五、操作方式（不移動手臂）

### 5.1 預覽模式

```powershell
py -3.12 main.py
```

預設只讀取相機、求解、計算座標及輸出檔案；不載入 SDK、不連線手臂。可使用 --camera 指定相機索引。

| 操作畫面／提示 | 操作 |
| --- | --- |
| Board size (8/9/10) | 輸入 N，例如 9 |
| Meowdoku Scanner | 棋盤外框與綠色框對齊 |
| SPACE / ESC | 按空白鍵掃描；ESC 取消 |
| Recognized Regions | 比對區域編號與實際棋盤，按任意鍵返回終端機 |
| Are all regions correct? | 完全相符才輸入 YES |
| Existing cats | 無貓咪輸入 NONE；有貓咪用 1-based，例如 1,3 4,6 |
| Meowdoku Solution | 紅圈是新答案格，綠圈是既有貓咪；按任意鍵回終端機 |
| Is the solution correct? | 確認無誤才輸入 YES |
| Preview complete | 預覽完成，手臂未連線及移動 |

掃描之後不可任意移動手機或手臂基座。若任何確認不正確，停止並重掃棋盤。

### 5.2 輸出結果

| 檔案 | 用途 |
| --- | --- |
| output/board.jpg | 裁切後的原始棋盤 |
| output/cell_*.png | 每格裁切圖 |
| output/recognized_regions.png | 疊加區域編號的辨識圖 |
| output/solution.png | 疊加答案的棋盤圖 |
| output/solution.json | N、區域矩陣、答案、既有貓咪及答案目標資料 |
| output/robot_targets.csv | 所有 N² 格的 XYZ、答案狀態及預計點擊次數 |

planned_taps 為 1 代表新答案格需要單次點擊；其他格為 0。既有貓咪不用再次點擊。solution.json 的 motion_verified 預設為 false，而且不會依據實體遊戲結果自動更新；這些資料是計畫，不是動作完成證明。

## 六、實機控制與安全

**本專案附帶的 HOME 與中繼點只適用原設備配置。新的安裝環境一律先用預覽與離線測試，不應直接執行原始路徑。下面實機功能為專題紀錄及原組員使用，並非通用即插即用控制器。**

### 6.1 實機前確認

- 使用第一代 DOBOT Magician，校正檔、手機、手臂基座與觸控筆安裝位置與原專題一致。
- 由熟悉設備的組員或老師監督，清空運動範圍、檢查筆尖與螢幕接觸、確認所有中繼點及路徑可達且無碰撞，並備妥可立即停止設備的方式。
- 先以 DobotStudio 確認原專題 HOME 狀態、警報、中繼路徑與接觸高度。結束 DobotStudio 的連線後再執行 Python。
- 預覽結果必須正確且遊戲關卡適用單次觸控。如果遊戲需要雙擊，不可假設單擊版本可以通關。

只有上述條件皆滿足且完成實體驗證後，原專題設備才使用：

```powershell
py -3.12 main.py --execute
```

實機入口要求 --execute，且區域及答案、起始 HOME、每個原始中繼點及第一次觸控都保留人工確認。無法確認時不要輸入 YES；任何異常立即停止並由人工重新檢查。不可依賴軟體停止來取代設備的實體安全措施。

### 6.2 運動與連線程式

- Python 使用 DobotDllType 介面建立 API、連線（115200），讀取 GetPose 與 GetAlarmsState。
- 原程式採 SDK 定義的 PTPMOVLXYZMode 做直線運動；透過佇列索引、XYZ 回報誤差及逾時判斷動作是否完成。XYZ 回報到位不等於筆尖接觸正確。
- 原主控檔的 SetPTPCommonParams 為速度與加速度 5/5，本整理版保留該值，未擅自改成其他正式未確認的參數。
- 點擊方式：先懸停、下降到接觸目標、抬回懸停，再前往下一格。單擊程式固定等待各 0.1 秒；是否能成功註冊觸控仍取決於實體硬體。
- 程式會在警報、逾時或取消時嘗試停止佇列；異常時不自動返回，以免未知位置移動造成碰撞。
- 目前不是具備完整閉迴路碰撞監控、力量限制或自動辨識遊戲點擊回饋的安全控制系統。

## 七、常見問題與排除

| 問題 | 先檢查／處理 |
| --- | --- |
| No module named cv2 / numpy | 使用 py -3.12 安裝 requirements.txt；確認 VS Code 選用同一 Python。 |
| Cannot open USB camera | 確認外接 USB 相機已連接，關閉占用相機的應用程式，確認 Windows 相機權限。可試 --camera 0 或 --camera 1。 |
| 出現內建鏡頭、手機相機畫面 | 調整相機索引，確認正確畫面再掃描。 |
| Expected N regions, but detected M | 檢查對齊、光照、反光與棋盤尺寸；先觀察 recognized_regions.png，不能忽略錯誤直接操作。 |
| No valid solution / Multiple solutions detected | 再核對區域矩陣與既有貓咪；這不是一定可用的答案，先不要操作。 |
| A must contain three finite [X,Y,Z] numbers | 校正模組使用 XYZ；不要使用早期僅 XY 的 JSON 檔。 |
| No module named DobotDllType | 僅實機模式需要 SDK；本機放入相容原廠 Python SDK 及依賴 DLL。 |
| DLL 載入失敗／位元不符 | 核對第一代 Magician 的 64-bit SDK、Python 位元及相依 DLL 是否齊全。 |
| Connection failed | 檢查 USB / 序列埠與 DobotStudio 是否占用連線。 |
| Live execution is locked... | 原裝置校正已改變；停留在預覽模式，原組員需重新驗證整條實體路徑。 |
| 筆尖偏移、觸控過深或位置錯誤 | 立即停止，確認 A/B/C/D 順序、外框而非格心、設備是否移動及接觸高度，不要增加壓力或以重複點擊掩蓋定位錯誤。 |

## 八、測試、成果與版本說明

本專題開發階段分為規則求解、影像掃描、區域辨識、SDK 連線、四角校正及整合控制。原始開發紀錄曾回報雙次點擊及 HOME 往返成功；最新保存單擊程式需以實體設備再驗證。本 GitHub 整理版保留單擊主架構、修正 XYZ 模組相容性、新增預覽預設及離線測試。

可執行的核心測試：

```powershell
py -3.12 -m unittest discover -s tests -v
py -3.12 -m compileall -q main.py meowdoku_solver.py robot_calibration.py demo.py tests
```

本次整理執行 10 項離線測試全部通過，另確認 Python 語法可編譯。由於整理環境沒有 OpenCV GUI、相機及機械手臂，不代表完整硬體整合測試已通過。量化測試可依 8、9、10 階各測 5 次以上，記錄辨識正確、解題、點擊正確、返回成功與時間；僅在取得實際數據後填寫。詳見[測試紀錄](TEST_RECORD.md)。

## 九、GitHub 上傳與繳交

1. 將專案壓縮檔解壓縮。
2. 建立一個名稱例如 meowdoku-robot 的 GitHub 儲存庫（Repository），欲交由老師觀看可依課程規定設定公開或取得老師的私有儲存庫存取權。
3. 從儲存庫的上傳檔案功能，將解壓縮後資料夾**內部**的 main.py、README.md、docs 等全部專案檔案及 .gitignore 放入儲存庫根目錄，確認 README.md 位於根目錄，而非再包一層 meowdoku-robot。
4. 檢查提交清單不含私人資料、SDK 的 DLL、個人權杖與 output/ 影像；提交（Commit）檔案。
5. 開啟 README，點選其中完整技術手冊的相對連結，確認能正常顯示。最後將真正的 GitHub 儲存庫網址填入期末專題報告。

原廠 SDK 與遊戲本身不是本專題自行開發的內容。若未確認重新散布權限，請勿將其上傳至公開儲存庫。組員須確認自製程式碼公開與授權方式；目前未替組員指定開源授權。
