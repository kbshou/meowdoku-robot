# 自主遊戲小手臂 | Meowdoku Robot

大葉大學電機工程學系｜嵌入式系統期末專題｜第二組

以固定 USB 攝影機辨識手機上的 Meowdoku 棋盤，由 Python 回溯演算法求解，經由四角 XYZ 校正將棋盤座標轉為第一代 DOBOT Magician 的點擊目標。本專題是自主遊戲操作原型；預設只掃描、求解與產生座標，不會連線或移動機械手臂。

## 專題功能

- 支援 8×8、9×9、10×10 棋盤，人工選擇尺寸並對齊掃描框。
- OpenCV 影像擷取、格子切割；LAB 色彩空間與 BFS 顏色區域辨識。
- 回溯搜尋與獨立規則驗證；若合法答案不唯一即停止。
- 四角 XYZ 雙線性內插，輸出棋盤與機械手臂目標座標。
- 原始設備的 DOBOT 操作模式：HOME、中繼點、懸停、單次觸控、抬升及返回 HOME，保留人工確認及異常停止。
- 不接相機、不接機械手臂即可執行離線範例與核心單元測試。

## 系統架構

```mermaid
flowchart TD
    A[USB 相機／手機棋盤] --> B[OpenCV 掃描與 N×N 分割]
    B --> C[LAB + BFS 區域辨識]
    C --> D{人工確認區域}
    D -->|正確| E[回溯求解與答案驗證]
    D -->|不正確| X[停止並檢查影像]
    E --> F{答案唯一且人工確認}
    F -->|否| X
    F -->|是| G[四角 XYZ 雙線性內插]
    G --> H[輸出影像、JSON、CSV]
    H --> I{是否指定實機模式}
    I -->|預設：否| J[預覽完成]
    I -->|是| K[人工安全確認與 SDK 控制]
    K --> L[觸控、抬升、返回 HOME]
```

## 快速開始（Windows）

1. 在 VS Code 開啟本專案資料夾，開啟 PowerShell 終端機。建議使用 Python 3.12 64-bit。
2. 安裝影像處理套件：

   ```powershell
   py -3.12 -m pip install -r requirements.txt
   ```

3. 不用相機、不用 SDK 的離線範例（4×4 自建測試矩陣，不是真實關卡）：

   ```powershell
   py -3.12 demo.py
   py -3.12 -m unittest discover -s tests -v
   ```

4. 接上 USB 攝影機，先執行預覽模式：

   ```powershell
   py -3.12 main.py
   ```

   相機編號不對時可試 `py -3.12 main.py --camera 0`（預設為 1）。依指示輸入 8、9 或 10，將棋盤對齊綠色定位框後按空白鍵。

5. 如需實機控制，請依[技術手冊：實機模式與安全檢查](docs/TECHNICAL_MANUAL.md)安裝原廠相容 SDK，確認原始設備配置、校正與路徑，並完成預覽驗證。**未確認路徑與接觸高度前，不得執行實機模式。**

## 檔案一覽

| 路徑 | 功能 |
| --- | --- |
| `main.py` | 掃描、辨識、求解、座標與可選擇的實機控制入口 |
| `meowdoku_solver.py` | 遊戲規則、回溯搜尋與答案驗證 |
| `robot_calibration.py` | 讀取 JSON 校正檔，計算 XYZ 中心 |
| `robot_calibration.json` | 原專題設備的四角 XYZ、懸停高度與 R 紀錄 |
| `demo.py` | 離線解題及座標示範 |
| `requirements.txt` | OpenCV 與 NumPy 套件 |
| `tests/test_core.py` | 求解規則及 XYZ 校正單元測試 |
| `docs/TECHNICAL_MANUAL.md` | 完整技術手冊 |
| `docs/TEST_RECORD.md` | 本整理版本的測試紀錄與待驗證清單 |
| `.gitignore` | 排除 SDK、DLL、輸出圖片等本機檔案 |

> `DobotDllType.py`、`DobotDll.dll` 等原廠 SDK 檔案需由使用者取得相容且有權使用的版本，放在本機與 `main.py` 同一層。本儲存庫未重新散布第三方 SDK。

## 成果與限制

本整理版本已通過 10 項離線單元測試及 Python 語法編譯檢查；相機、辨識率、實際觸控、HOME 往返與整體完成時間仍需要實體環境驗證。原始專題曾回報雙擊版成功，新單擊版須再測。原始校正與中繼路徑僅對應原組員量測的配置，不可直接套用其他設備。

實際遊戲影片：連結已提供於課程專題報告。

## 使用說明與權利

詳細安裝、操作、演算法與除錯說明見[完整技術手冊](docs/TECHNICAL_MANUAL.md)。本專題是課程原型，未附原廠 SDK、遊戲 App 或遊戲素材；原廠軟體與遊戲各有其權利。專題程式碼授權須由組員另行確認。
