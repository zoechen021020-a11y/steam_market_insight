# 🎮 Steam 遊戲市場洞察 (Steam Market Insight)

這是一個專為**獨立遊戲開發者**與**遊戲產業投資者**打造的數據驅動市場分析工具。透過分析大量的 Steam 遊戲資料，並結合 **Google Gemini AI**，本工具能幫助使用者挖掘高潛力的遊戲標籤組合、追蹤市場趨勢，以及制定最佳定價策略。

## ✨ 核心功能

系統內建三大分析模組，並提供雙視角 AI 顧問（👨‍💻 **開發者模式** / 💰 **投資者模式**）：

### 1. 🧪 靈感實驗室 (Apriori 關聯分析)
*   **功能**：透過 Apriori 演算法，挖掘 Steam 遊戲標籤 (Tags) 背後的「黃金組合」。
*   **視覺化**：呈現互動式「關聯基因圖譜 (Sunburst Chart)」，一眼看出哪些標籤搭配最受歡迎、最具獨特性。
*   **AI 顧問**：
    *   *開發者*：自動篩選高關聯標籤，激發創意玩法組合。
    *   *投資者*：透過 Lift (關聯強度) 與 Support (覆蓋率) 評估賽道規模與獲利護城河。

### 2. ⏳ 趨勢時光機 (市場生命週期追蹤)
*   **功能**：輸入感興趣的遊戲標籤，分析該類型遊戲近年的發行量、平均營收與下載量走勢。
*   **視覺化**：呈現供需趨勢折線圖與長條圖。
*   **AI 顧問**：
    *   *開發者*：判斷當下是否為進場好時機，避開紅海。
    *   *投資者*：進行供需剪刀差分析，尋找「量縮價漲」的高價值機會，預測未來上市窗口。

### 3. 🗺️ 市場人氣地圖 (定價策略與口碑分析)
*   **功能**：透過散佈圖交叉比對「價格」、「好評率」與「預估銷量」，快速定位市場藍海。
*   **互動**：自訂條件篩選 (類型、標籤、支援方式)，並可儲存多次篩選條件進行「戰略比一比」。
*   **AI 顧問**：
    *   *開發者*：尋找玩家心中的「價格甜蜜點」，避免定價失誤導致負評。
    *   *投資者*：分析不同價格區間的 ARPU (每用戶平均營收)，評估產品定價權。

## 🛠️ 技術架構

*   **前端介面**：[Streamlit](https://streamlit.io/)
*   **資料處理**：Pandas, Numpy
*   **視覺化圖表**：Plotly
*   **關聯分析演算法**：Apyori
*   **AI 整合**：Google GenAI SDK (Gemini 2.5 Flash)

## 🚀 快速開始

### 前置作業
1.  **資料來源與準備**：本專案分析使用的原始資料集來自 [Kaggle: Steam Games Dataset](https://www.kaggle.com/datasets/fronkongames/steam-games-dataset/data)。因為 GitHub 有單一檔案 100MB 的限制，大型的 `games.csv` 等檔案不會隨專案上傳。若要自行運行測試，請先至上述連結下載資料，並確保在專案根目錄下有正確的 `games.csv` 以及分析用的 `precomputed_rules.csv`，工具才能正常運作。
2.  **API 金鑰**：請前往 Google AI Studio 申請 Gemini API Key。在網頁啟動後，於側邊欄貼上金鑰即可啟用 AI 顧問。

### 安裝與執行

1. 安裝所需套件 (建議在虛擬環境中執行)：
   ```bash
   pip install -r requirements.txt
   ```

2. 啟動 Streamlit 應用程式：
   ```bash
   streamlit run app.py
   ```

3. 開啟瀏覽器，前往 `http://localhost:8501` 即可開始使用！

## 📂 專案結構說明
*   `app.py`: 主程式進入點，負責介面導覽與全域狀態管理。
*   `scatter.py`: 實作「市場人氣地圖」模組。
*   `time_machine.py`: 實作「趨勢時光機」模組。
*   `test_apriori.py`: 實作「靈感實驗室」模組。
*   `ai_consultant.py`: 負責與 Gemini API 溝通，內建高度客製化的 Prompt 角色模板。
*   `utils.py`: 資料預處理與共用工具函式。
*   `cleaning.py` / `calculate_rules.py`: 資料清理與關聯規則預處理腳本。
