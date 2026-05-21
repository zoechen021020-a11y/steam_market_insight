import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import utils
import ai_consultant # 記得引入剛剛更新的模組

def render_trend_time_machine(df):
    st.markdown("### ⏳ 趨勢時光機")
    st.caption("探索標籤的市場生命週期：這類型是正在起飛，還是已經過氣？")

    # --- 0. 資料預處理 (保持原本邏輯) ---
    date_col = 'Release date' 
    revenue_col = 'estimated_revenue'
    sales_col = 'sales_volume' 
    reviews_col = 'total_reviews'

    if date_col not in df.columns:
        st.error(f"❌ 資料中找不到 '{date_col}' 欄位。")
        return

    # (略: 日期轉換與銷量估算的程式碼保持不變...)
    if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
        try:
            df[date_col] = pd.to_datetime(df[date_col], errors='coerce')
        except:
            return
    df['Year'] = df[date_col].dt.year
    if sales_col not in df.columns:
        if reviews_col in df.columns:
            df[sales_col] = df[reviews_col] * 30 
        else:
            df[sales_col] = 0

    st.divider()

    # --- 1. 使用者輸入 ---
    all_tags = utils.separate_comma_data(df, 'Tags')
    trend_tag = st.selectbox("📈 選擇你想觀察趨勢的標籤:", [""] + all_tags)
    
    if trend_tag:
        col_opt1, col_opt2 = st.columns(2)
        with col_opt1:
            show_revenue = st.checkbox("顯示「平均營收」 (含金量)", value=True)
        with col_opt2:
            show_downloads = st.checkbox("顯示「平均下載量」 (人氣度)", value=True)

        # --- 2. 資料聚合 ---
        mask = df['Tags'].str.contains(trend_tag, case=False, na=False)
        trend_df = df[mask].copy()
        trend_df = trend_df.dropna(subset=['Year'])
        trend_df['Year'] = trend_df['Year'].astype(int)
        trend_df = trend_df[trend_df['Year'] >= 2014]

        agg_rules = {'Name': 'count', sales_col: 'mean'}
        if revenue_col in trend_df.columns:
            agg_rules[revenue_col] = 'mean'
        
        yearly_stats = trend_df.groupby('Year').agg(agg_rules).rename(columns={'Name': 'Game_Count'}).reset_index()

        if yearly_stats.empty:
            st.warning("此標籤沒有足夠的時間序列資料。")
            return

        # --- 3. 繪圖 (保持原本 Plotly 程式碼) ---
        fig = go.Figure()
        # (Bar: 發行量)
        fig.add_trace(go.Bar(x=yearly_stats['Year'], y=yearly_stats['Game_Count'], name='發行數量', marker_color='rgba(200, 200, 200, 0.5)', yaxis='y'))
        # (Line: 營收)
        if show_revenue and revenue_col in yearly_stats.columns:
            fig.add_trace(go.Scatter(x=yearly_stats['Year'], y=yearly_stats[revenue_col], name='平均營收', mode='lines+markers', line=dict(color='rgb(219, 64, 82)', width=3), yaxis='y2'))
        # (Line: 下載量)
        if show_downloads:
            fig.add_trace(go.Scatter(x=yearly_stats['Year'], y=yearly_stats[sales_col], name='平均下載量', mode='lines+markers', line=dict(color='rgb(55, 83, 109)', width=3, dash='dot'), yaxis='y2'))

        fig.update_layout(
            title=dict(text=f"📊 <b>{trend_tag}</b> 市場趨勢", font=dict(size=20)),
            xaxis=dict(title='年份', tickmode='linear'),
            yaxis=dict(title='發行數量 (款)', showgrid=False),
            yaxis2=dict(title='數值', overlaying='y', side='right', showgrid=True),
            legend=dict(x=0.01, y=0.99, bgcolor='rgba(255,255,255,0.8)'),
            hovermode="x unified",
            height=500
        )
        st.plotly_chart(fig, use_container_width=True)

        # --- 4. 靜態數據解讀 (保持原本邏輯) ---
        if len(yearly_stats) >= 2:
            recent_stats = yearly_stats.tail(3) # 取近3年
            start_row = recent_stats.iloc[0]
            end_row = recent_stats.iloc[-1]
            years_diff = end_row['Year'] - start_row['Year']
            
            # 安全計算成長率
            count_growth = (end_row['Game_Count'] - start_row['Game_Count']) / max(1, start_row['Game_Count'])
            
            if show_downloads:
                val_growth = (end_row[sales_col] - start_row[sales_col]) / max(1, start_row[sales_col])
                val_label = "下載量"
            elif show_revenue and revenue_col in yearly_stats.columns:
                val_growth = (end_row[revenue_col] - start_row[revenue_col]) / max(1, start_row[revenue_col])
                val_label = "營收"
            else:
                val_growth = 0
                val_label = "數值"

            st.markdown("### 📈 數據快照")
            col1, col2 = st.columns(2)
            col1.metric(f"近 {years_diff:0.0f} 年發行量變化", f"{end_row['Game_Count']:0.0f} 款", f"{count_growth:.1%}")
            col2.metric(f"近 {years_diff:0.0f} 年{val_label}變化", f"{end_row[sales_col]:,.0f} (est.)", f"{val_growth:.1%}")

            # ==========================================
            # 🔥 新增：AI 趨勢操盤手
            # ==========================================
            st.divider()
            st.subheader("🤖 AI 趨勢操盤手 (Trend Analyst)")
            st.caption("由 Gemini AI 深入解讀供需曲線，判斷現在是否為進場良機。")

            # 1. 取得 API Key
            with st.sidebar:
                # 這裡檢查是否已經在別頁輸入過 Key，如果有就共用
                if 'gemini_api_key' not in st.session_state:
                    st.session_state['gemini_api_key'] = ""
                
                api_key_input = st.text_input(
                    "輸入 Gemini API Key (用於趨勢分析):", 
                    value=st.session_state['gemini_api_key'],
                    type="password",
                    key="trend_api_key_input"
                )
                # 同步回 session state
                if api_key_input:
                    st.session_state['gemini_api_key'] = api_key_input

            # 2. 準備 AI 需要的數據 (將 DataFrame 轉成文字描述)
            # 我們提供最近 5 年的數據，讓 AI 看得更長遠
            ai_data_df = yearly_stats.tail(5).copy()
            ai_data_str = ""
            for index, row in ai_data_df.iterrows():
                rev_str = f", Avg Revenue: ${row[revenue_col]:.0f}" if revenue_col in yearly_stats.columns else ""
                ai_data_str += f"- {int(row['Year'])}年: 發行 {int(row['Game_Count'])} 款, Avg Downloads: {row[sales_col]:.0f}{rev_str}\n"

            summary_str = f"近{years_diff:0.0f}年發行量成長: {count_growth:.1%}, {val_label}成長: {val_growth:.1%}"
            
            # 🔥 新增：投資者專屬的「擁擠度數據」
            if count_growth > val_growth + 0.1: # 供給 > 需求 10% 以上
                investor_note = f"\n⚠️ **警訊**：供給成長 ({count_growth:.1%}) 大幅超過需求成長 ({val_growth:.1%})，單品效率正在下降 (Dilution)。"
            elif val_growth > count_growth + 0.1:
                investor_note = f"\n🚀 **機會**：需求成長 ({val_growth:.1%}) 大幅超過供給成長 ({count_growth:.1%})，市場處於飢渴狀態。"
            else:
                investor_note = "\n⚖️ **平衡**：供給與需求同步成長，市場結構穩定。"
            
            # 根據模式決定傳什麼
            if st.session_state.get('ai_mode') == 'investor':
                final_summary = summary_str + investor_note
            else:
                final_summary = summary_str
                
            # 3. 觸發按鈕
            if st.button("📊 請 AI 分析市場走勢"):
                if not st.session_state['gemini_api_key']:
                    st.error("請先在側邊欄輸入 Gemini API Key！")
                else:
                    with st.spinner(f"🔍 AI 正在分析 {trend_tag} 的歷年供需數據..."):
                        analysis_result = ai_consultant.analyze_market_trend(
                            api_key=st.session_state['gemini_api_key'],
                            tag=trend_tag,
                            yearly_data_str=ai_data_str,
                            summary_stats=final_summary,
                            mode=st.session_state.get('ai_mode', 'developer')
                        )
                        
                        st.markdown("---")
                        st.markdown(analysis_result)
                        st.download_button("📥 下載這份報告", analysis_result, file_name=f"{trend_tag}_AI_{st.session_state.get('ai_mode', 'developer')}模式趨勢分析報告.txt")

        else:
            st.info("數據年份不足，無法進行趨勢分析。")