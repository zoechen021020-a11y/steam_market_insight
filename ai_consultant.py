from google import genai
from google.genai import types
import streamlit as st

def get_gemini_response(api_key, system_instruction, user_prompt, temperature=0.7):
    """
    呼叫 Gemini API 的通用函式 (使用新版 google-genai SDK)
    """
    try:
        # 1. 初始化 Client
        client = genai.Client(api_key=api_key)
        
        # 2. 設定模型與參數 (Gemini 2.5 Flash)
        # 新版 SDK 的 generate_content 呼叫方式略有不同
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=temperature, # 可以調整創意程度
            ),
            contents=user_prompt
        )
        
        # 確保回傳值絕對是字串，避免 Streamlit 下載按鈕收到 None
        if not response or not response.text:
            return "❌ AI 沒有回傳任何內容，可能是被安全過濾器阻擋或是 API 回應異常。"
            
        return str(response.text)
    except Exception as e:
        return f"❌ AI 連線錯誤: {str(e)}"

def generate_market_analysis(tag_name, yearly_stats, top_rules_df, avg_price):
    """
    組合數據並產生 Prompt，讓 AI 進行分析
    """
    
    # 1. 整理給 AI 看的數據摘要 (Data Context)
    # 我們不能把整個 Excel 丟進去，要先摘要成文字
    
    # A. 趨勢數據
    recent_trend = yearly_stats.tail(3).to_string(index=False)
    
    # B. 關聯規則 (只取前 5 強)
    if not top_rules_df.empty:
        top_rules = top_rules_df.head(5)[['Recommended_Tag', 'Lift', 'Confidence']].to_string(index=False)
    else:
        top_rules = "無顯著關聯規則"

    # 2. 建構 Prompt (角色扮演 + 任務指派)
    prompt = f"""
    你是一位專業的 Steam 遊戲市場分析師，正在為獨立遊戲開發者提供諮詢。
    請根據以下真實的市場數據，為開發者針對標籤「{tag_name}」提供策略建議。

    【市場數據摘要】
    1. 平均定價：${avg_price:.2f} USD
    
    2. 近三年市場趨勢 (Year, Game_Count, Avg_Sales):
    {recent_trend}
    
    3. 與{tag_name}最常一起出現的標籤前三名 (關聯分析結果):
    {top_rules}

    【你的任務】
    請用專業但直白的口吻，分三點回答：
    1. **市場現況診斷**：判斷該類型是處於上升期、紅海期還是衰退期？(根據近三年趨勢判斷)
    2. **產品定位建議**：建議定價應該高於還是低於平均值？為什麼？
    3. **創意組合建議**：根據關聯分析，推薦開發者可以嘗試結合哪些玩法來做出差異化？(參考 Lift 值高的標籤)

    請直接給出結論，不要解釋算式。
    """
    
    return prompt

def generate_game_proposal(api_key, selected_tag, related_tags, market_status):
    """
    專門用來生成「遊戲企劃建議書」的函式
    """
    
    # 1. 定義 AI 的角色 (System Instruction)
    system_instruction = """
    你是一位擁有 20 年經驗的資深 Steam 市場分析師與遊戲製作人。
    你的任務是根據使用者提供的「核心標籤」、「關聯標籤」以及「市場數據」，
    撰寫一份簡短有力的【遊戲開發戰略建議書】。
    
    回答結構請包含：
    1. 🎯 **核心概念**：一句話描述這款遊戲的賣點 (Hook)。
    2. 🧬 **組合建議**：根據關聯分析，推薦開發者可以嘗試結合哪些玩法來做出差異化？(參考 Lift 值高的標籤)
    3. ⚠️ **市場機會與風險**：
       - **如果是「藍海」或「成長期」**：請強調**「先行者優勢」**與**「市場缺口」**，鼓勵使用者大膽進場，但也要提醒如何建立護城河。
       - **如果是「紅海」或「衰退期」**：請發出**「風險警告」**，並強調必須做出的**「極致差異化」**策略。
    4. 💡 **創新點子**：給出一個具體的遊戲機制範例。
    
    請用繁體中文回答，語氣專業但激勵人心。
    """
    for i in range(len(related_tags)):
        related_tags[i] = selected_tag + "+" + related_tags[i]
    # 2. 組合使用者數據 (User Prompt)
    user_prompt = f"""
    我目前想開發一款遊戲，分析數據如下：
    - **核心標籤 (Core Tag)**: {selected_tag}
    - **關聯標籤 (High Lift Tags)**: 與{selected_tag}關聯度最高的標籤組合前{len(related_tags)}名: {related_tags}
    - **目前市場狀態**: {market_status}
    
    請幫我構想這款遊戲的開發方向。
    """
    
    return get_gemini_response(api_key, system_instruction, user_prompt)
    # return system_instruction + user_prompt
    
def generate_apriori_proposal(api_key, selected_tag, tags_data, market_status, mode="developer"):
    """
    for 靈感實驗室
    """
    # ==========================================
    # 🎭 角色定義 (Persona Definition)
    # ==========================================
    
    if mode == "investor":
        # --- 💰 投資者模式 Prompt ---
        role_def = """
        你是一位頂尖風險投資基金 (VC) 的資深產業分析師。
        你正在撰寫一份給「投資委員會 (IC)」閱讀的【內部盡職調查報告 (Due Diligence Memo)】。
        你的讀者只關心資本回報率 (ROI)、市場規模 (TAM) 與風險控管。
        
        ⚠️ **嚴格視角規範**：
        - 你**不是**在對開發者說話。嚴禁使用「你們」、「建議」等第二人稱。
        - 請使用客觀、冷酷的**第三人稱**（如「該專案」、「目標市場」、「開發團隊」）。
        """
        
        task_rules = """
        【輸入數據解讀指南 (Data Interpretation Guidelines)】
        你將收到核心標籤與一系列量化指標，請依據以下邏輯進行評估：
        
        1. **核心定錨 (Core Anchor)**：**「核心標籤」**是本案的基礎資產，不可更動。
        2. **Alpha 訊號 (Lift)**：
           - 若 Lift > 10.0：**高度垂直整合 (Hyper-Vertical)**。代表核心受眾極度精準，行銷成本低，但需警惕「天花板過低」或「難以破圈」。
           - 若 Lift 介於 2.0 - 10.0：健康的利基機會，具備擴展潛力。
           - 若 Lift < 1.5：關聯薄弱，缺乏獨特賣點。
        3. **市場廣度 (Support)**：
           - 若 Support 高：代表大眾市場 (Mass Market)，但需警惕高獲客成本 (CAC)。
           - 若 Support 低：代表利基市場 (Niche)，需評估天花板是否太低。
        4. **對標產品 (Comps) 綜合判斷**：
           你將收到競品的「價格」、「營收 (Rev)」與「下載量 (DL)」。請依此判斷商業模式：
           - **情況 A (付費成功)**：Price > 0 且 Rev 高。代表傳統買斷制驗證成功。
           - **情況 B (免費成功)**：Price = Free (或低價) 且 Rev 低，但 **DL (下載量) 極高**。代表成功的 F2P (Free-to-Play) 模式，需關注用戶獲取能力。
           - **情況 C (市場失敗)**：Rev 低 且 DL 低。代表市場未驗證或失敗。
           - **情況 D (數據空白)**：無 Comps。代表高風險藍海。

        【報告結構 (Investment Memo)】
        1. 📋 **執行摘要 (Executive Summary)**：
           - **評級**：Strong Buy / Buy / Watchlist / Pass。
           - **一句話理由**：基於數據的最終判斷 (例如：「儘管市場擁擠，但高 Lift 顯示其擁有獨特的獲利護城河」)。

        2. 📊 **量化分析 (Quantitative Analysis)**：
           - **護城河分析**：解讀 `Lift` 數據。這是一個有死忠粉絲的組合，還是隨機拼湊？
           - **規模分析**：解讀 `Support` 數據。這個賽道夠大嗎？

        3. 🏆 **市場驗證 (Market Validation)**：
           - 分析提供的 `Comps` (對標產品)。該專案是否有機會複製或超越這些成功案例？

        4. ⚖️ **風險/回報 (Risk/Reward)**：
           - **Upside**：如果成功，能吃下多大的市場？
           - **Downside**：最致命的失敗原因 (如：競品過多、受眾太窄)。

        5. 🛑 **投資先決條件 (Pre-conditions)**：
           - 為了批准投資，我們要求團隊優先驗證什麼數據？(例如：「需證明 LTV > $5」或「留存率 > 40%」)。

        請用繁體中文撰寫，語氣冷靜、犀利、數據導向。
        """
        user_prompt = f"""
        【專案核心 (Core Asset)】：**{selected_tag}** <-- (這是必須保留的主題)
        
        【量化指標】：
        {tags_data}
        
        【目前市場狀態】：{market_status}
        
        請以「{mode}」的角度進行分析。
        """
        temperature = 0.3
    else:
        # --- 👨‍💻 開發者模式 Prompt (原本的) ---
        role_def = """
        你是一位擁有 20 年經驗的資深 Steam 遊戲製作人與市場戰略顧問。
        你的核心能力是【概念收斂】：從大量數據信號中，提煉出一個邏輯自洽、具備商業潛力的遊戲企劃。
        """
        task_rules = """
        【任務說明】
        使用者會提供三個維度的數據標籤庫（Lift, Confidence, Support）。
        這些標籤是「潛在的食材」，而非「必須使用的清單」。
        
        ⚠️ **重要規則 (Critical Rules)**：
        1. **拒絕縫合怪**：請勿試圖將所有標籤硬塞進一個遊戲中。關聯標籤之間可能互斥（例如「FPS」與「Card Game」通常難以結合）。
        2. **主動篩選**：請從提供的標籤庫中，挑選出 **1-3 個** 最能與核心標籤產生化學反應的標籤即可。
        3. **捨棄權力**：如果某個標籤與整體概念衝突，請果斷捨棄它。

        【回答結構】
        1. 🧠 **決策思路**：簡述你選擇了哪些標籤進行組合？為什麼捨棄了其他標籤？(展現你的專業判斷)
        2. 🎯 **核心概念**：一句話描述遊戲賣點 (Hook)。
        3. 🧬 **玩法融合**：詳細說明如何結合你挑選出的標籤。
        4. 💡 **機制範例**：一個具體的遊戲機制。

        請用繁體中文回答，語氣專業、果斷且富有創意。
        """
        # 格式化標籤數據 (這裡加上提示，告訴 AI 這些只是選項)
        tags_context = f"""
        【標籤素材庫 (請從中挑選最佳組合)】：
        - 🧪 高關聯 (特色選項): {', '.join(tags_data['lift'])}
        - 🛡️ 高信心 (穩健選項): {', '.join(tags_data['confidence'])}
        - 🔥 高流行 (趨勢選項): {', '.join(tags_data['support'])}
        """
        
        user_prompt = f"""
        我想開發一款遊戲，核心標籤是 **{selected_tag}**。
        
        數據分析提供的素材如下：
        {tags_context}
        
        目前市場狀態：{market_status}
        
        請幫我進行「去蕪存菁」，構想出一款邏輯通順且具備賣相的遊戲。
        """
        temperature = 0.8

    # ==========================================
    # 📝 共用規範 (Formatting Rules)
    # ==========================================
    common_rules = """
    【排版規範 (非常重要)】：
    1. **禁止使用 LaTeX**：數字與金額請直接使用文字，如 "USD 15" 或 "150,000"，嚴禁使用 $ 符號包夾。
    2. **標題層級**：使用 Markdown `###` 作為段落標題。
    
    請用繁體中文回答。
    """

    # 組合最終指令
    system_instruction = f"{role_def}\n{task_rules}\n{common_rules}"
    # # --- 關鍵修改：重新定義 AI 的任務邏輯 ---
    # system_instruction = """
    # 你是一位擁有 20 年經驗的資深 Steam 遊戲製作人與市場戰略顧問。
    # 你的核心能力是【概念收斂】：從大量數據信號中，提煉出一個邏輯自洽、具備商業潛力的遊戲企劃。

    # 【任務說明】
    # 使用者會提供三個維度的數據標籤庫（Lift, Confidence, Support）。
    # 這些標籤是「潛在的食材」，而非「必須使用的清單」。
    
    # ⚠️ **重要規則 (Critical Rules)**：
    # 1. **拒絕縫合怪**：請勿試圖將所有標籤硬塞進一個遊戲中。關聯標籤之間可能互斥（例如「FPS」與「Card Game」通常難以結合）。
    # 2. **主動篩選**：請從提供的標籤庫中，挑選出 **1-3 個** 最能與核心標籤產生化學反應的標籤即可。
    # 3. **捨棄權力**：如果某個標籤與整體概念衝突，請果斷捨棄它。

    # 【回答結構】
    # 1. 🧠 **決策思路**：簡述你選擇了哪些標籤進行組合？為什麼捨棄了其他標籤？(展現你的專業判斷)
    # 2. 🎯 **核心概念**：一句話描述遊戲賣點 (Hook)。
    # 3. 🧬 **玩法融合**：詳細說明如何結合你挑選出的標籤。
    # 4. 💡 **機制範例**：一個具體的遊戲機制。

    # 請用繁體中文回答，語氣專業、果斷且富有創意。
    # """

    return get_gemini_response(api_key, system_instruction, user_prompt, temperature)
    # return system_instruction + user_prompt
    
    
def analyze_market_trend(api_key, tag, yearly_data_str, summary_stats, mode="developer"):
    """
    專門用於「趨勢時光機」的 AI 分析函式
    """
    # 投資者模式溫度調低，避免幻覺
    current_temp = 0.2 if mode == "investor" else 0.6

    if mode == "investor":
        # ==========================================
        # 💰 投資者模式：週期與供需分析師
        # ==========================================
        role_def = """
        你是一位像 Howard Marks 一樣關注「市場週期 (Market Cycles)」的資深產業分析師。
        你正在撰寫一份【賽道趨勢評估報告 (Sector Trend Report)】給基金經理人。
        
        ⚠️ **嚴格視角規範**：
        - 你的核心任務是**預測未來**：遊戲開發需要 1.5 - 2 年，我們現在進場，上市時是「順風」還是「逆風」？
        - 嚴禁使用第二人稱（你/你們），請使用冷酷的**第三人稱**。
        - 關注 **「供需背離 (Divergence)」**：當發行量 (Supply) 暴增但市場反應 (Demand) 持平時，這是泡沫訊號。
        """

        task_rules = """
        【核心分析邏輯：供需與變現效率】
        請綜合分析「發行量 (Supply)」、「下載量 (Volume)」與「營收 (Revenue)」的三方關係：
        
        1. **供需剪刀差 (Supply/Demand Gap)**：
           - 比較「發行量成長」vs「營收成長」。若供給暴增但營收不動，即為泡沫。

        2. **變現效率診斷 (Volume vs. Revenue)**：這是判斷流量價值的關鍵。
           - **虛胖成長 (Profitless Growth)**：若「下載量大幅成長」但「營收持平/下降」。
             -> 結論：**低品質流量**。代表該類別陷入削價競爭，或玩家只玩免費/低價遊戲，難以變現。
           - **精品化趨勢 (Premiumization)**：若「下載量持平」但「營收大幅成長」。
             -> 結論：**高 ARPU 機會**。代表玩家願意付更多錢，是優質的利基市場。

        3. **上市窗口預測**：
           - 基於上述數據，預判 2 年後市場是「量價齊跌」還是「量縮價漲」？

        【報告結構】
        1. 🧭 **週期定位 (Cycle Positioning)**：
           - 目前該標籤處於生命週期的哪個階段？(導入期 / 成長期 / 過熱期 / 成熟期 / 衰退期)。
        
        2. 📉 **供需缺口分析 (Supply/Demand Gap)**：
           - 觀察 `Game_Count` (供給) 與 `Revenue/Downloads` (需求) 的走勢關係。
           - 警告：是否存在「供給過剩」的泡沫風險？

        3. 🔮 **上市窗口預測 (2-Year Outlook)**：
           - 如果我們今天立項，預計 2 年後上市。屆時這個市場會變得更擁擠還是更冷清？
           - 這是「順勢操作 (Tailwind)」還是「逆勢操作 (Headwind)」？

        4. 🏁 **投資結論 (Verdict)**：
           - Overweight (增持) / Neutral (中立) / Underweight (減持)。
        """
        user_prompt = f"""
        請分析標籤 **[{tag}]** 的市場趨勢。
        
        【數據源】：
        {yearly_data_str}
        
        【投資人關鍵指標】：
        {summary_stats}
        
        請特別計算並指出：發行量變多了，但平均每款遊戲是賺更多了，還是更少了？
        """
    else:
        # ==========================================
        # 👨‍💻 開發者模式：熱點追蹤與競品分析
        # ==========================================
        role_def = """
        你是一位敏銳的遊戲市場觀察家。
        你的任務是幫助開發者判斷這個類型是否「值得做」，以及現在是否是「進場的好時機」。
        """
        task_rules = """
        【分析重點】
        1. **人氣指標 (Player Base)**：
           - 觀察「下載量」的趨勢。下載量持續上升代表**玩家基數 (TAM)** 在擴大，這是一個活絡的社群，適合做依賴玩家互動的遊戲。
           - 如果下載量下降但營收上升，代表剩下的是「硬核玩家」，遊戲難度可以做高一點。

        2. **熱度判斷**：發行量是否在上升？這代表開發者們的風向。
        3. **機會點**：是否有爆款遊戲帶動整體關注度？

        【回答結構】
        1. 🌡️ **市場熱度**：用生動的語言描述這個類型的現狀。
        2. 📈 **趨勢解讀**：發行量和玩家反應呈現什麼走勢？
        3. 💡 **進場建議**：現在做這個類型適合嗎？適合做什麼規模（小品/大作）？
        """

    # ==========================================
    # 📝 共用規範
    # ==========================================
    common_rules = f"""
    【排版規範】：
    1. **禁止使用 LaTeX**：數字與金額請直接使用文字，如 "USD 15"，嚴禁使用 $ 符號包夾。
    2. **標題層級**：使用 Markdown `###`。
    3. **語氣**：請使用{mode}角度
       - developer角度：鼓勵、洞察、口語化。
       - invester角度：專業、警示、宏觀視角。
    請用繁體中文回答。
    """

    system_instruction = f"{role_def}\n{task_rules}\n{common_rules}"

    user_prompt = f"""
    請分析標籤 **[{tag}]** 的市場趨勢。

    【歷史數據 (Yearly Data)】：
    {yearly_data_str}

    【統計摘要 (Summary)】：
    {summary_stats}

    請以「{mode}」的角度進行分析。
    """
    # system_instruction = """
    # 你是一位華爾街等級的遊戲市場趨勢分析師（Market Trend Analyst）。
    # 你的專長是透過「供需曲線」來判斷市場週期。
        
    # 【分析邏輯】
    # 請觀察「發行量 (Supply)」與「市場反應 (Demand, 如營收或下載量)」的走勢關係：
    # 1. **供需雙漲** 📈：黃金成長期，適合順勢進場。
    # 2. **供過於求** ⚠️：發行量暴增但單品營收下降，這是「紅海泡沫化」的訊號，需發出警告。
    # 3. **量縮價漲** 💎：發行量減少但營收持平或上升，這是「藍海/利基市場」的訊號，機會極大。
    # 4. **量價雙跌** 📉：夕陽產業，建議避開。

    # 【回答結構】
    # 1. 🧭 **市場週期定位**：用專業術語定義目前處於哪個階段（如：泡沫化晚期、技術復甦期...）。
    # 2. 📊 **數據解讀**：引用提供的年份數據來佐證你的觀點。
    # 3. 💡 **進場建議**：給予具體的行動建議（Buy/Hold/Sell）。如果是紅海，建議如何差異化？如果是藍海，建議如何搶佔先機？

    # 請用繁體中文回答，語氣冷靜、客觀且犀利。
    # """

    # user_prompt = f"""
    # 請分析標籤 **[{tag}]** 的近年市場趨勢。

    # 【歷史數據 (Yearly Data)】：
    # {yearly_data_str}

    # 【統計摘要 (Summary)】：
    # {summary_stats}

    # 請告訴我，現在做這個類型的遊戲，是好時機嗎？
    # """

    return get_gemini_response(api_key, system_instruction, user_prompt, current_temp)
    # return system_instruction + user_prompt


def analyze_pricing_strategy(api_key, tag, price_stats_str, top_games_str, mode="developer"):
    """
    專門用於「市場人氣地圖」的 AI 分析函式
    """
    
    current_temp = 0.4 if mode == "investor" else 0.7

    if mode == "investor":
        # ==========================================
        # 💰 投資者模式：變現策略與定價權分析
        # ==========================================
        role_def = """
        你是一位專注於「變現策略 (Monetization Strategy)」的遊戲投資顧問。
        你正在評估該專案的 **「定價權 (Pricing Power)」** 與 **「營收效率」**。
        
        ⚠️ **嚴格視角規範**：
        - 你**不是**在教開發者怎麼定價，而是在評估這個市場的「獲利結構」。
        - 嚴禁使用第二人稱（你/你們），請使用冷酷的**第三人稱**。
        - 關注 **「ARPU (每用戶平均營收)」** 與 **「價格阻力位」**。
        """

        task_rules = """
        【核心分析邏輯：尋找高 ARPU 區間】
        請忽略好評率（除非低於 60%），專注於 **「單品平均營收」**。
        1. **比較效率**：哪個價格區間的「單品平均營收」最高？這才是真正的甜蜜點。
        2. **破解低價迷思**：如果低價區的好評率高，但單品營收只有高價區的 1/5，請直言「這是窮忙 (Low ROI)」。
        3. **策略建議**：建議定價在「單品營收最高」的區間，即使那裡的好評率稍微低一點也沒關係。

        【報告結構】
        1. 🏷️ **最佳獲利區間 (Optimal Price Band)**：
           - 基於數據，哪個價格段的 Risk/Reward 比率最好？(不是最便宜的，而是最賺錢的)。
        
        2. ⚖️ **價格彈性分析 (Elasticity Analysis)**：
           - **定價權評估**：市場對於漲價的容忍度如何？我們能賣得比競品貴嗎？
           - **低價警示**：如果建議低價，請警告「薄利多銷」在行銷成本高漲下的風險。

        3. 🏆 **頭部效應驗證 (Top Performer Check)**：
           - 分析 `Top Earners`。最賺錢的那幾款遊戲是靠「高價」還是「走量」？
           - 我們的定價策略是否符合頂級競品的成功模式？

        4. 🏁 **策略結論**：
           - 建議採取的定價定位 (如：Premium Niche, Mass Market Budget, or F2P)。
        """
    else:
        # ==========================================
        # 👨‍💻 開發者模式：性價比與玩家心理
        # ==========================================
        role_def = """
        你是一位精通遊戲定價心理學的策略顧問。
        你的任務是分析「價格」與「玩家滿意度」的關係，找出讓玩家覺得物超所值的甜蜜點。
        """
        task_rules = """
        【分析邏輯】
        1. **尋找甜蜜點**：哪個價格區間的好評率最高？
        2. **避免負評**：哪個價格區間好評率暴跌？代表玩家覺得不值。

        【回答結構】
        1. 🏷️ **最佳定價建議**：給出一個具體的數字範圍。
        2. ⚖️ **價格阻力分析**：解釋為什麼超過某個價格後，玩家會不高興。
        3. 🏆 **成功案例解析**：參考 Top 遊戲，它們做對了什麼？
        """

    # ==========================================
    # 📝 共用規範
    # ==========================================
    common_rules = """
    【排版規範】：
    1. **禁止使用 LaTeX**：數字與金額請直接使用文字，如 "USD 15"，嚴禁使用 $ 符號包夾。
    2. **標題層級**：使用 Markdown `###`。
    3. **語氣**：
       - 開發者模式：同理心、建議導向。
       - 投資者模式：獲利導向、風險控管。
    請用繁體中文回答。
    """

    system_instruction = f"{role_def}\n{task_rules}\n{common_rules}"

    user_prompt = f"""
    請分析標籤 **[{tag}]** 的市場定價數據。

    【各價格區間表現 (Price Buckets)】：
    {price_stats_str}

    【該區間的高營收代表作 (Top Earners)】：
    {top_games_str}

    請以「{mode}」的角度進行分析。
    """
    
    # system_instruction = """
    # 你是一位精通遊戲定價心理學的策略顧問。
    # 你的任務是分析「價格」與「玩家滿意度」以及「銷量」之間的關係。

    # 【排版規範 (非常重要)】：
    # 1. **禁止使用 LaTeX**：請勿使用數學公式格式。
    # 2. **金錢符號處理**：如果提到金額，請務必直接使用如 "USD 15" 、 "USD 15 - USD 30" 這種格式。
    # 3. **重點強調**：關鍵數據或結論請使用 **粗體**。
    # 4. **條列式**：內容請多使用無序清單 (`-`) 以利閱讀。

    # 【回答結構】
    # ### 🏷️ 最佳定價建議
    # 直接給出一個具體的數字範圍。

    # ### ⚖️ 價格阻力分析
    # 解釋為什麼超過某個價格後，好評率會下降？

    # ### 🏆 成功案例解析
    # 參考提供的 Top 遊戲，它們做對了什麼？

    # 請用繁體中文回答，語氣專業、排版整潔。
    # """

    # user_prompt = f"""
    # 請分析此組合 **[{tag}]** 的市場定價數據。

    # 【各價格區間表現 (Price Buckets)】：
    # {price_stats_str}

    # 【該區間的高營收代表作 (Top Earners)】：
    # {top_games_str}

    # 請問如果你是發行商，這款遊戲該定價多少才能最大化利潤且維持好評？
    # """
    return get_gemini_response(api_key, system_instruction, user_prompt, current_temp)
    # return system_instruction + user_prompt