import streamlit as st
import utils, scatter, time_machine, test_apriori

if 'comparison_list' not in st.session_state:
    st.session_state['comparison_list'] = []

st.set_page_config(layout="wide", page_title="Steam Market Insight")

# 1. 讀取資料
df = utils.load_data('games.csv')
filtered_df = df.copy()
# df.to_csv("loaded data.csv", index=False)

st.title("🎮 Steam 遊戲市場洞察")

# 在 app.py 或主程式的開頭

with st.sidebar:
    st.header("🧠 AI 顧問設定")
    
    # 模式切換開關
    ai_mode = st.radio(
        "選擇分析視角:",
        ("👨‍💻 開發者模式", "💰 投資者模式"),
        help="切換 AI 的思考邏輯：開發者關注創意與執行，投資者關注風險與回報。"
    )
    
    # 將模式存入 session state 方便傳遞
    # 簡單處理字串，只取 "developer" 或 "investor"
    mode_key = "investor" if "投資者" in ai_mode else "developer"
    st.session_state['ai_mode'] = mode_key

# Navigation
st.sidebar.header('Navigation')
menu = ['🧪 靈感實驗室', '⏳ 趨勢時光機', "🗺️ 市場人氣地圖"]
choice = st.sidebar.selectbox("Menu",menu)
if choice == '🗺️ 市場人氣地圖':
    scatter.run_scatter_analysis(filtered_df)
elif choice =='⏳ 趨勢時光機':
    time_machine.render_trend_time_machine(filtered_df)
elif choice =='🧪 靈感實驗室':
    test_apriori.test_apriori(filtered_df)