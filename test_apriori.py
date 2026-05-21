import streamlit as st
import pandas as pd
from apyori import apriori
import utils, ai_consultant
import plotly.express as px

# --- 1. 計算邏輯 ---
@st.cache_data(show_spinner=False)
def calculate_association_rules(df, min_support=0.01, min_lift=1.5):
    # (這部分保持不變，負責算數學)
    transactions = df['Tags'].dropna().astype(str).apply(
        lambda x: [t.strip() for t in x.split(',')]
    ).tolist()

    rules = apriori(transactions, min_support=min_support, min_lift=min_lift, min_length=2)
    
    results = []
    for rule in rules:
        for ordered_stat in rule.ordered_statistics:
            if len(ordered_stat.items_base) > 0 and len(ordered_stat.items_add) == 1:
                
                results.append({
                    'Base_Tag': " + ".join(ordered_stat.items_base),
                    'Recommended_Tag': list(ordered_stat.items_add)[0], # 直接取字串，不用 join
                    'Support': rule.support,
                    'Confidence': ordered_stat.confidence,
                    'Lift': ordered_stat.lift,
                    'Rule_ID': frozenset(ordered_stat.items_base | ordered_stat.items_add)
                })
    return pd.DataFrame(results)

def remove_nsfw_games(df, tags_column='Tags'):
    nsfw_tags = [
        "Hentai", 
        "NSFW", 
        "Nudity", 
        "Sexual Content"
    ]
    # 1. 定義要移除的關鍵字 (用 '|' 連接，做成 Regex 格式: "Hentai|NSFW|Nudity...")
    nsfw_pattern = '|'.join(nsfw_tags)
    
    # 2. 找出「不包含」這些關鍵字的列 (使用 ~ 符號反轉選取)
    # case=False 代表不分大小寫
    # na=False 確保沒有標籤的資料不會報錯
    clean_df = df[~df[tags_column].str.contains(nsfw_pattern, case=False, na=False)]
    
    return clean_df

def render_sunburst_chart(rules_df, center_tag):
    """
    rules_df: 已經篩選並排序好的推薦結果 DataFrame
              欄位應包含 ['Recommended_Tag', 'Confidence', 'Lift', 'Support']
    center_tag: 圓心的標籤名稱 (使用者選的那個)
    """
    
    # 1. 準備繪圖資料
    # 我們需要構造一個包含 Parent-Child 關係的 DataFrame
    # 這裡很簡單：Parent 永遠是 center_tag (圓心)，Child 是 Recommended_Tag
    
    plot_df = rules_df.copy()
    plot_df['Parent'] = center_tag  # 建立父節點欄位
    
    # 為了讓圓心也能顯示數據，我們通常不需要手動加圓心那一行，
    # Plotly 的 path 參數會自動處理階層。
    
    # 2. 畫圖
    fig = px.sunburst(
        plot_df,
        path=['Parent', 'Recommended_Tag'], # 定義階層：內圈 -> 外圈
        values='Confidence',                # 扇形大小：代表成功率/信心水準
        color='Lift',                       # 顏色深淺：代表關聯強度
        color_continuous_scale='RdBu_r',    # 紅藍配色 (紅色代表強關聯)
        title=f"🧬 {center_tag} 的基因圖譜：最佳搭配分析",
        hover_data={'Support': ':.3f'}      # 滑鼠懸停時顯示流行度
    )
    
    # 3. 美化圖表
    fig.update_traces(
        textinfo="label+percent entry", # 顯示標籤名 + 佔比
        insidetextorientation='radial'  # 文字放射狀排列
    )
    
    fig.update_layout(
        margin=dict(t=40, l=0, r=0, b=0),
        height=500
    )
    
    return fig

def render_global_sunburst(rules_df):
    """
    rules_df: 全域分析算出來的規則表 (包含 Base_Tag 和 Recommended_Tag)
    """
    # 1. 資料清理與準備
    plot_df = rules_df.copy()
    
    # 2. 畫圖 (三層結構)
    fig = px.sunburst(
        plot_df,
        path=['Base_Tag', 'Recommended_Tag'], # 關鍵差異：這裡有三層
        values='Confidence',                # 扇形大小：成功率 (或改成 Support 看流行度)
        color='Lift',                       # 顏色深淺：關聯強度
        color_continuous_scale='RdBu_r',    # 紅藍配色
        title="🌐 全域市場熱點：高關聯標籤生態系",
        hover_data={'Support': ':.3f'}
    )
    
    # 3. 美化
    fig.update_traces(
        textinfo="label+percent entry",
        insidetextorientation='radial'
    )
    
    fig.update_layout(
        margin=dict(t=40, l=0, r=0, b=0),
        height=600 # 全域圖通常資訊較多，可以設高一點
    )
    
    return fig

def test_apriori(df):
    # 載入資料
    # df = st.session_state.get('df', pd.DataFrame()) 
    
    st.markdown("### 🧪 靈感實驗室")
    st.caption("數據驅動的靈感庫：挖掘標籤背後的「黃金組合」，找出能提升成功率的潛力玩法搭配。")

    # --- 2. 介面優化：從「原始資料」產生完整選單 ---
    # 這樣就算那個標籤沒有任何規則，使用者還是能在選單上看到它
    sorted_all_tags = utils.separate_comma_data(df,'Tags')

    st.info(f"💡 目前系統收錄了 {len(sorted_all_tags)} 個標籤供分析。")

    choice = st.sidebar.selectbox("參數設定",['預設 min_support=0.005, min_lift=1.5', '自訂參數'])
    
    if choice == '自訂參數':
        select_min_support = st.sidebar.number_input("選擇 min_support:",0.001,0.05,0.005,format="%.3f")
        select_min_lift  = st.sidebar.number_input("min_lift",0.001,10.0, 1.000000001)
        rules_df = calculate_association_rules(df, min_support=select_min_support, min_lift=select_min_lift) 
        
    elif choice == '預設 min_support=0.005, min_lift=1.5':
        rules_df = pd.read_csv("precomputed_rules.csv")
        rules_df = remove_nsfw_games(rules_df, 'Base_Tag')
        rules_df = remove_nsfw_games(rules_df, 'Recommended_Tag')

    # select_min_support = st.sidebar.number_input("選擇 min_support:",0.001,0.050,0.05,format="%.3f")
    # select_min_lift  = st.sidebar.number_input("選擇 min_lift",0.001,10.0, 1.000000001)
    # rules_df = calculate_association_rules(df, min_support=select_min_support, min_lift=select_min_lift) 
    
    selected_tag = st.sidebar.selectbox(
        "🔍 選擇你的核心標籤:",
        options=[""] + sorted_all_tags, 
        index=0
    )
    
    # 這裡建議把 min_support 調低到 0.01，這樣像 Zombies (1.8%) 這種邊緣標籤才有機會被算進去
    # 如果資料量大覺得慢，可以讓使用者自己在 UI 上調整 "最小支持度"
    # rules_df = calculate_association_rules(df, min_support=select_min_support) 

    st.divider()

    # --- 3. 顯示邏輯 (包含錯誤處理與提醒) ---

    if selected_tag == "":
        # === 模式 A: 全域熱門 ===
        st.subheader("🔥 市場上最熱門的「黃金組合」")
        if not rules_df.empty:
            global_top = rules_df.sort_values(by='Lift', ascending=False).drop_duplicates(subset=['Rule_ID'])
            st.dataframe(global_top[['Base_Tag', 'Recommended_Tag', 'Lift', 'Support']].head(10), hide_index=True)
            st.plotly_chart(render_global_sunburst(global_top.head(10)), use_container_width=True)
        else:
            st.warning("目前參數設定下找不到任何強關聯規則，請嘗試降低 min_support。")

    else:
        # === 模式 B: 針對性推薦 ===
        st.subheader(f"💡 針對「{selected_tag}」的分析結果")
        
        # 先檢查這個標籤在原始資料中出現幾次
        tag_count = df['Tags'].str.contains(selected_tag, case=False, na=False).sum()
        tag_freq = tag_count / len(df)
        
        col1, col2 = st.columns(2)
        col1.metric("標籤出現次數", f"{tag_count} 次")
        col2.metric("市場佔有率", f"{tag_freq*100:.1f}%")
        
        # 檢查是否有計算出規則
        if rules_df.empty:
            # 這種情況很少見，通常是因為 min_support 設太高導致整個 rules_df 都是空的
            filtered_rules = pd.DataFrame()
        else:
            # 篩選規則
            mask = rules_df['Base_Tag'].apply(lambda x: selected_tag in x.split(' + '))
            filtered_rules = rules_df[mask].copy()

        if filtered_rules.empty:
            # 這裡就是你要的「提醒」
            st.warning(f"⚠️ 找不到關於 **{selected_tag}** 的強關聯組合。")
            
            # 給出具體原因
            if tag_count < 407:
                st.caption("原因：此標籤樣本數太少（小於總資料量的 0.5%），統計上不具顯著性，無法計算可信的關聯規則。")
            else:
                st.caption("原因：此標籤雖然有出現，但它的搭配非常發散（跟誰都搭一點，沒有固定的黃金搭檔），或者 min_support 門檻設太高了。")
                
        else:
            # 有結果就正常顯示
            
            # 1. 篩選規則 (保持不變)
            mask = rules_df['Base_Tag'].apply(lambda x: selected_tag in x.split(' + '))
            target_rules = rules_df[mask].copy()
            
            # 2. 去重與擇優 (新增邏輯)
            # 針對每一個 "Recommended_Tag" (推薦結果)，我們只保留 Confidence 最高的那一筆
            # 這樣 "2D" 就只會出現一次 (取 82.6% 那筆)
            best_rules = target_rules.sort_values(by='Confidence', ascending=False).drop_duplicates(subset=['Recommended_Tag'], keep='first')

            # 3. 顯示結果
            display_df = best_rules[['Recommended_Tag', 'Confidence', 'Lift', 'Support']].copy()
            display_df['Confidence'] = display_df['Confidence'].apply(lambda x: f"{x*100:.1f}%")
            display_df.columns = ['推薦搭配', '成功率/信心', '關聯強度', '流行度']
            
            st.dataframe(display_df, use_container_width=True, hide_index=True)
            
            # 可以加個小註解解釋
            st.caption("註：若同一標籤有多種組合路徑，系統僅顯示成功率最高的一組。")
            

            st.subheader("🎨 視覺化：關聯基因圖譜")
            st.caption("圖表解讀：扇形越大代表「越多人這樣搭配 (Confidence)」，顏色越紅代表「化學反應越強 (Lift)」。")
            
            # 呼叫畫圖函式
            # 注意：display_df 的欄位名稱要對應一下，如果是中文欄位名要改回英文或調整函式
            # 假設你的 display_df 欄位是中文，我們先做個對照
            chart_data = display_df.rename(columns={
                '推薦搭配': 'Recommended_Tag', 
                '成功率/信心': 'Confidence', # 注意這裡如果是字串 "80%" 要轉回數值 0.8
                '關聯強度': 'Lift',
                '流行度': 'Support'
            })
            
            # 處理百分比字串轉數值 (如果你的 display_df 已經轉成字串的話)
            if chart_data['Confidence'].dtype == 'object':
                chart_data['Confidence'] = chart_data['Confidence'].str.rstrip('%').astype(float) / 100

            fig = render_sunburst_chart(chart_data, selected_tag)
            st.plotly_chart(fig, use_container_width=True)
        
            st.divider()
            st.markdown("### 🤖 AI 戰略顧問 (Powered by Gemini)")
            st.caption("讓 AI 閱讀上方的分析數據，為您生成一份客製化的報告書。")

            # 1. 獲取 API Key (建議放在 Sidebar 最下方，或是用 st.secrets)
            with st.sidebar:
                st.divider()
                st.markdown("### 🔑 AI 設定")
                api_key = st.text_input("輸入 Gemini API Key:", type="password", help="請至 Google AI Studio 申請")
                # 如果你有設環境變數或 st.secrets，可以自動填入
                # if 'GEMINI_API_KEY' in st.secrets:
                #     api_key = st.secrets['GEMINI_API_KEY']
            
            # 2. 準備要餵給 AI 的資料
            # 我們只取前 3 個 Lift 最高的標籤給 AI，避免資訊過載
            if not chart_data.empty and selected_tag != "":
                
                # 簡單判斷市場狀態 (你可以換成之前寫的 analyze_trend_cycle 的結果)
                market_context = (selected_tag + " 標籤出現 " + f"{tag_count} 次，" + "市場佔有率 " + f"{tag_freq*100:.1f}%") 
                
                # ... 在呼叫 AI 之前 ...

                # 1. 取得目前的模式 (假設你已經存入 session_state)
                current_mode = st.session_state.get('ai_mode', 'developer')

                # 2. 根據模式準備不同的數據包
                if current_mode == 'investor':
                    # === 💰 投資者模式：數據導向 (Data-Driven) ===
                    
                    # (A) 處理 Lift (尋找 Alpha)
                    # 我們需要具體的數值來證明 "Why this combo?"
                    high_lift_df = chart_data.sort_values(by='Lift', ascending=False).head(3)
                    lift_info = []
                    for _, row in high_lift_df.iterrows():
                        # 格式：Tag (Lift: 5.2x, Conf: 60%)
                        lift_info.append(f"{row['Recommended_Tag']} (Lift: {row['Lift']:.2f}x, Conf: {row['Confidence']:.1%})")
                    
                    # (B) 處理 Support (評估 TAM/飽和度)
                    high_supp_df = rules_df.sort_values(by='Support', ascending=False).head(3)
                    supp_info = []
                    for _, row in high_supp_df.iterrows():
                        # 格式：Tag (Market Penetration: 25%)
                        supp_info.append(f"{row['Recommended_Tag']} (覆蓋率: {row['Support']:.1%})")
                        
                    # (C) 尋找對標產品 (Comps) - 進階版：加入標籤基因分析
                    top_lift_tag = high_lift_df.iloc[0]['Recommended_Tag'] if not high_lift_df.empty else ""
                    comps_str = "無顯著對標產品"
                    
                    if top_lift_tag:
                        mask = (df['Tags'].str.contains(selected_tag, case=False, na=False)) & \
                            (df['Tags'].str.contains(top_lift_tag, case=False, na=False))
                        
                        # 排序策略：綜合考量營收與下載
                        candidate_comps = df[mask].copy()
                        
                        if not candidate_comps.empty:
                            top_revenue = candidate_comps.sort_values(by='estimated_revenue', ascending=False).head(3)
                            
                            comps_list = []
                            for _, row in top_revenue.iterrows():
                                price_tag = "Free" if row['Price'] == 0 else f"${row['Price']}"
                                rev_m = row['estimated_revenue'] / 1000000
                                dl_k = row['sales_volume'] / 1000
                                
                                # --- 🔥 關鍵新增：擷取競品標籤 (基因) ---
                                # 假設 Tags 是逗號分隔字串，我們只取前 5 個最相關的，避免 Prompt 太長
                                # (Steam 原始資料通常會把熱門標籤排前面)
                                # --- 🔥 修正：基因排序優化 ---
                                comp_tags_raw = [t.strip() for t in str(row['Tags']).split(',')]
                                
                                # 定義要優先顯示的重要標籤 (核心 + 高關聯)
                                priority_tags = [selected_tag, top_lift_tag]
                                
                                # 1. 先抓出在 priority 中的標籤 (且確實存在於該遊戲標籤裡)
                                # 使用 set 來去除重複，並保持 priority 的順序
                                front_tags = [t for t in priority_tags if any(p.lower() == t.lower() for p in comp_tags_raw)]
                                
                                # 2. 再抓出剩下的標籤 (排除掉已經在 front_tags 的)
                                # 這裡要注意大小寫比對的問題，簡單起見我們假設 Steam 標籤格式相對固定
                                rest_tags = [t for t in comp_tags_raw if t not in front_tags]
                                
                                # 3. 組合並取前 5 個
                                final_tags = (front_tags + rest_tags)[:5]
                                comp_tags_display = ", ".join(final_tags)

                                # 格式： 《遊戲名》 (Price, Rev, DL) [Tags: ...]
                                comp_info = (
                                    f"《{row['Name']}》"
                                    f"(Price: USD {price_tag}, Rev: USD {rev_m:.1f}M, DL: {dl_k:.0f}k) "
                                    f"[Tags: {comp_tags_display}]"
                                )
                                comps_list.append(comp_info)
                            
                            comps_str = "\n    ".join(comps_list) # 用換行讓排版好看一點

                    # 組合給 AI 的字串 (更新 Comps 說明)
                    tags_data_package = f"""
                    【📊 關鍵量化指標 (Quantitative Metrics)】
                    - 🚀 **Alpha 訊號 (High Lift)**: {', '.join(lift_info)} 
                    - 🌊 **市場廣度 (High Support)**: {', '.join(supp_info)}
                    - 🏆 **市場對標 (Comps)**: {comps_str}
                    """

                else:
                    # A. 取出 Lift 最高的 3 個 (創新點)
                    top_lift = chart_data.sort_values(by='Lift', ascending=False).head(3)['Recommended_Tag'].tolist()
                    
                    # B. 取出 Confidence 最高的 3 個 (穩健點)
                    top_conf = chart_data.sort_values(by='Confidence', ascending=False).head(3)['Recommended_Tag'].tolist()
                    
                    # C. 取出 Support 最高的 3 個 (流行點)
                    top_supp = chart_data.sort_values(by='Support', ascending=False).head(3)['Recommended_Tag'].tolist()
                    
                    # 打包成字典
                    tags_data_package = {
                        'lift': top_lift,
                        'confidence': top_conf,
                        'support': top_supp
                    }
                    
                    st.markdown("🎯 核心標籤: " + selected_tag)
                    st.markdown("🧪 高關聯標籤: " + ', '.join(tags_data_package['lift']))
                    st.markdown("🛡️ 高信心標籤: " + ', '.join(tags_data_package['confidence']))
                    st.markdown("🔥 高流行標籤: " + ', '.join(tags_data_package['support']))
                    st.markdown("📊 市場狀態: " + market_context)
                    # st.markdown(utils.separate_comma_data(display_df, '推薦搭配'))
                # 3. 觸發按鈕
                if st.button("✨ 生成 AI 建議"):
                    if not api_key:
                        st.error("請先在側邊欄輸入 Gemini API Key！")
                    else:
                        with st.spinner("🤖 AI 正在分析數據，請稍候..."):
                            # 呼叫我們剛剛寫的函式
                            advice = ai_consultant.generate_apriori_proposal(
                                api_key=api_key,
                                selected_tag=selected_tag,
                                tags_data=tags_data_package,
                                market_status=market_context,
                                mode=st.session_state.get('ai_mode', 'developer')
                            )
                            
                            # 顯示結果
                            st.markdown("---")
                            st.success("✅ 分析完成！以下是您的專屬建議：")
                            st.markdown(advice)
                            # (選用) 加入下載按鈕
                            st.download_button("📥 下載這份報告", advice, file_name=f"{selected_tag}_AI_{st.session_state.get('ai_mode', 'developer')}模式關聯標籤分析報告.txt")
                            
            elif selected_tag == "":
                st.info("👈 請先在左側選擇一個核心標籤，AI 才能為您提供建議。")
            else:
                st.warning("⚠️ 目前沒有足夠的關聯數據供 AI 分析。")