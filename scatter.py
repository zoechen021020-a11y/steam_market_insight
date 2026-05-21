import streamlit as st
import pandas as pd
from plotly import express as px
import numpy as np
import utils, ai_consultant

def run_scatter_analysis(filtered_df):
    Genres = utils.separate_comma_data(filtered_df, 'Genres')
    Tags = utils.separate_comma_data(filtered_df, 'Tags')
    Categories = utils.separate_comma_data(filtered_df, 'Categories')
    
    st.markdown("### 🗺️ 市場人氣地圖")
    st.caption("市場定位分析：一眼看穿競品的「定價策略」與「玩家口碑」分布，尋找高獲利的藍海區間。")
    
    with st.expander("📖 點擊查看：如何解讀這張地圖？", expanded=False):
        st.markdown("""
        * **橫軸 (X-Axis) - 價格 (Price USD)**：代表產品的**定價策略**。越往右側代表定價越高，通常是高品質或 3A 級作品的戰場。
        * **縱軸 (Y-Axis) - 好評率 (Positive Rate)**：代表產品的**口碑與品質**。越上方代表玩家滿意度越高（建議關注 80% 以上的區域）。
        * **氣泡大小 (Bubble Size) - 下載量/銷量**：代表產品的**市場熱度與變現能力**。氣泡越大，代表該遊戲越賺錢或越普及。
        * **顏色 (Color) - 發行時間**：代表產品的**新鮮度**。深色/暖色系通常代表近期發行的新遊戲，可用於觀察最新市場趨勢。

        #### 💡 策略分析視角：
        1.  **左上角 (低價 + 高好評)**：**「高CP值區」**。這裡是獨立遊戲最密集的區域，競爭激烈，依靠薄利多銷與創意取勝。
        2.  **右上角 (高價 + 高好評)**：**「精品/神作區」**。通常是大氣泡聚集地，代表叫好又叫座的成功案例，是開發者的終極目標。
        3.  **右下角 (高價 + 低好評)**：**「定價失誤區」**。氣泡通常很小，代表定價過高但內容無法滿足玩家期待，是我們需要避免的定價陷阱。
        4.  **顏色分佈**：若某個區域充滿了代表「近期」的顏色且氣泡很大，代表該定價區間或類型是**目前的市場風口**。
        """)
    
    # 2. 側邊欄篩選
    with st.sidebar:
        st.header("🎛️ 參數設定")
        
        # --- 關鍵修改：使用 st.form 將篩選條件包起來 ---
        with st.form(key='filter_form'):
            # 價格篩選
            price_filter = st.slider("💰 選擇價格範圍", 0.00, 100.00, (0.00, 60.00))
            
            # 類型篩選
            selected_genres = st.multiselect(
                "📜 選擇遊戲類型:",
                options=Genres,
                default=[],
                help="例如：Action, Free to play..."
            )
            
            # 標籤篩選
            selected_tags = st.multiselect(
                "🏷️ 選擇遊戲標籤:",
                options=Tags,
                default=[], 
                help="例如：Pixel Graphics + Roguelike"
            )

            # 方式篩選
            selected_categories = st.multiselect(
                "🎮 選擇遊戲方式:",
                options=Categories,
                default=[],
                help="例如：Single-player, Multi-player, Full controller support..."
            )
            
            # 這裡必須使用 form_submit_button，這才是「一次送出」的關鍵
            submit_button = st.form_submit_button(label='篩選')
            
        # --- 篩選邏輯 (移出 if button 區塊) ---
        # 因為用了 st.form，上述變數 (selected_genres 等) 只有在按下「篩選」後才會更新成新值
        # 若沒按按鈕，它們會保持上一次的狀態 (或預設值)，所以我們直接依據變數值過濾即可
        
        filtered_df = filtered_df[
            (filtered_df['Price'] >= price_filter[0]) & 
            (filtered_df['Price'] <= price_filter[1])
        ]
        
        for genre in selected_genres:
            filtered_df = filtered_df[
                filtered_df['Genres'].str.contains(genre, case=False, na=False)
            ]
        for tags in selected_tags:
            filtered_df = filtered_df[
                filtered_df['Tags'].str.contains(tags, case=False, na=False)
            ]
        for cat in selected_categories:
            filtered_df = filtered_df[
                filtered_df['Categories'].str.contains(cat, case=False, na=False, regex=False)
            ]
            
        # 顯示目前的篩選結果數量
        st.write(f"🔍 篩選後遊戲數: {len(filtered_df)}")

        # 儲存結果 (這部分保持在 form 之外，因為它不屬於篩選條件)
        st.markdown("---")
        st.header("📸 儲存目前搜尋條件")
        
        # 確保 session_state 中有 list
        if 'comparison_list' not in st.session_state:
            st.session_state['comparison_list'] = []

        snapshot_name = st.text_input("替這次分析取個名", value=f"分析 #{len(st.session_state['comparison_list'])+1}")
        
        if st.button("➕ 加入比較清單"):
            # 1. 收集當下的篩選條件
            genres_str = ", ".join(selected_genres) if selected_genres else "All"
            tags_str = ", ".join(selected_tags) if selected_tags else "All"
            
            # 2. 計算指標
            median_rev = filtered_df['estimated_revenue'].median() if not filtered_df.empty else 0
            median_sales = filtered_df['sales_volume'].median() if not filtered_df.empty else 0
            avg_rating = filtered_df['rating'].mean() if not filtered_df.empty else 0
            game_count = len(filtered_df)
            avg_price = filtered_df['Price'].mean() if not filtered_df.empty else 0
            
            # 3. 打包
            snapshot = {
                "名稱": snapshot_name,
                "遊戲數": game_count,
                "營收中位數": f"${median_rev:,.0f}",
                "銷量中位數": f"{median_sales:,.0f}",
                "平均好評": f"{avg_rating:.1%}",
                "價格區間": f"${filtered_df['Price'].min()} - ${filtered_df['Price'].max()}",
                "平均價格": f"${avg_price:,.0f}",
                "類型": genres_str,
                "標籤": tags_str
            }
            
            # 4. 存入
            st.session_state['comparison_list'].append(snapshot)
            st.success(f"已儲存分析：{snapshot_name}")

    # --- 3. 氣泡大小與繪圖邏輯 (保持不變，因為現在 filtered_df 已經是處理過的了) ---
    filtered_df['sales_size_proxy'] = np.power(filtered_df['sales_volume'], 0.3)

    if not filtered_df.empty:
        filtered_df['date_numeric'] = filtered_df['Release date'].astype('int64') // 10**9
    else:
        filtered_df['date_numeric'] = 0

    has_valid_data = not filtered_df.empty and filtered_df['Release date'].notna().any()

    if has_valid_data:
        min_date = filtered_df['Release date'].min()
        max_date = filtered_df['Release date'].max()
        tick_dates = pd.date_range(start=min_date, end=max_date, periods=6)
        tick_vals = tick_dates.astype('int64') // 10**9
        tick_text = tick_dates.strftime('%Y-%m')
    else:
        tick_vals = []
        tick_text = []

    # --- 4. 繪圖 ---
    if filtered_df.empty:
        st.warning("⚠️ 目前的篩選條件找不到任何遊戲，請放寬價格或條件。")
    else:
        fig = px.scatter(
            data_frame=filtered_df,
            x='Price',
            y='rating',
            size='sales_size_proxy',
            size_max=50,
            
            color='date_numeric',
            color_continuous_scale='Viridis',
            
            hover_name='Name',
            hover_data={
                'sales_size_proxy': False,
                'rating': ':.1%',
                'Price': ':.2f',
                'sales_volume': ':,.0f',
                'estimated_revenue': ':,.0f',
                'Release date': '|%Y-%m-%d',
                'Genres': True,
                'total_reviews': True,
                'date_numeric': False
            },
            
            title=f"市場人氣地圖：價格 vs 好評率 (氣泡大小=銷量)",
            labels={
                'rating': '好評率 (百分比)', 
                'Price': '價格 (USD)',
                'sales_volume': '預估下載量', 
                'estimated_revenue': '預估營收',
                'Release date': '發行日期',
                'Genres': '遊戲類型',
                'total_reviews': '總評論數'
            },
            opacity=0.75,
            height=650,
            template='plotly_dark'
        )

        # 輔助線與標示 (保持原樣)
        avg_rating = filtered_df['rating'].mean()
        avg_price = filtered_df['Price'].mean()
        med_price = filtered_df['Price'].median()

        fig.add_vline(x=0, line_dash="solid", line_color="#4BFF4B", annotation_text="免費遊戲", annotation_position="bottom left")
        fig.add_hline(y=avg_rating, line_dash="dot", line_color="#FF4B4B", annotation_text=f'好評率平均{avg_rating:.1%}', annotation_position="top left")

        if avg_price >= med_price: 
            fig.add_vline(x=avg_price, line_dash="dot", line_color="Blue", annotation_text=f"價格平均${avg_price:.2f}", annotation_position="top right")
            fig.add_vline(x=med_price, line_dash="dot", line_color="Yellow", annotation_text=f"價格中位數${med_price:.2f}", annotation_position="top left")
        else: 
            fig.add_vline(x=avg_price, line_dash="dot", line_color="Blue", annotation_text=f"價格平均${avg_price:.2f}", annotation_position="top left")
            fig.add_vline(x=med_price, line_dash="dot", line_color="Yellow", annotation_text=f"價格中位數${med_price:.2f}", annotation_position="top right")

        fig.update_yaxes(tickformat=".0%", range=[0, 1.05])
        fig.update_xaxes(tickprefix="$")

        fig.update_coloraxes(
            colorbar=dict(
                tickvals=tick_vals,
                ticktext=tick_text,
                title="發行時間"
            )
        )

        st.plotly_chart(fig, width='stretch')
        
    st.divider()

    st.subheader("🤖 AI 定價策略師")
    st.caption("讓 AI 分析這張圖表，找出獲利甜蜜點。")
            
    # API Key 輸入 (使用 Session State 避免重打)
    if 'gemini_api_key' not in st.session_state:
        st.session_state['gemini_api_key'] = ""
            
    # 如果還沒輸入過，才顯示輸入框
    if not st.session_state['gemini_api_key']:
            st.session_state['gemini_api_key'] = st.text_input("輸入 Gemini API Key:", type="password", key="scatter_api_key")

    # 只有當有資料時才允許分析
    if st.button("💰 分析最佳定價策略"):
        if not st.session_state['gemini_api_key']:
            st.error("請輸入 API Key！")
        else:
            # 1. 準備數據：分箱統計 (Data Binning)
            analysis_df = filtered_df.copy()
            bins = [0, 5, 15, 30, 60, 1000]
            labels = ['銅板價 (<USD 5)', '低價區 (USD 5 - USD 15)', '中價區 (USD 15 - USD 30)', '高價區 (USD 30 - USD 60)', '3A大作 (>USD 60)']
            analysis_df['Price_Range'] = pd.cut(analysis_df['Price'], bins=bins, labels=labels, right=False)
                    
            price_stats = analysis_df.groupby('Price_Range', observed=True).agg(
                Game_Count=('Name', 'count'),
                Avg_Rating=('rating', 'mean'),
                Median_Sales=('sales_volume', 'median'),
                Total_Revenue=('estimated_revenue', 'sum') # 新增：算總營收
            ).reset_index()
                    
            # 轉文字
            stats_str = ""
            for index, row in price_stats.iterrows():
                if row['Game_Count'] > 0:
                    # 🔥 算出「單品營收效率」
                    rev_per_game = row['Total_Revenue'] / row['Game_Count']
                            
                    # 根據模式給不同數據
                    if st.session_state.get('ai_mode') == 'investor':
                        # 投資者看：含金量 (Rev Efficiency)
                        stats_str += (
                            f"- **{row['Price_Range']}**: "
                            f"單品平均營收 ${rev_per_game:,.0f}, " # 重點看這個
                            f"好評率 {row['Avg_Rating']:.1%}\n"
                        )
                    else:
                        # 開發者看：好評率與數量
                        stats_str += (
                            f"- **{row['Price_Range']}**: "
                            f"遊戲數 {row['Game_Count']}, "
                            f"好評率 {row['Avg_Rating']:.1%}\n" # 重點看這個
                        )

            # Top Games 參考
            top_games = analysis_df.sort_values(by='estimated_revenue', ascending=False).head(3)
            top_games_str = "\n".join([f"- 《{r['Name']}》: USD {r['Price']}, 好評 {r['rating']:.1%}" for i, r in top_games.iterrows()])

            # 呼叫 AI
            with st.spinner("🤖 AI 正在計算性價比..."):
                advice = ai_consultant.analyze_pricing_strategy(
                    api_key=st.session_state['gemini_api_key'],
                    tag=f"Genres: {selected_genres}, Tags: {selected_tags}, Categories: {selected_categories}", 
                    price_stats_str=stats_str,
                    top_games_str=top_games_str,
                    mode=st.session_state.get('ai_mode', 'developer')
                )
                st.markdown(advice)


    # --- 顯示比較結果區域 ---
    if 'comparison_list' in st.session_state and st.session_state['comparison_list']:
        st.markdown("---")
        st.subheader("📊 戰略比一比 (Comparison Table)")
        comp_df = pd.DataFrame(st.session_state['comparison_list'])
        st.dataframe(comp_df, use_container_width=True, hide_index=True)
        
        if st.button("🗑️ 清空比較清單"):
            st.session_state['comparison_list'] = []
            st.rerun()