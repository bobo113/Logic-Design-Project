import streamlit as st
import pandas as pd
import sympy
from sympy.logic.boolalg import SOPform

# 匯入 Schemdraw 繪圖套件的新版標準寫法
import schemdraw
import schemdraw.elements as elm
import schemdraw.logic as logic

# ==========================================
# 輔助函式：把數學邏輯符號轉成「工程數位邏輯符號」
# ==========================================
def format_logic_eq(eq):
    s = sympy.latex(eq)
    s = s.replace(r'\wedge', r'\cdot')
    s = s.replace(r'\vee', '+')
    s = s.replace(r'\neg Q_{1}', r"Q_1'")
    s = s.replace(r'\neg Q_{0}', r"Q_0'")
    s = s.replace(r'\neg X', r"X'")
    s = s.replace(r'\neg ', r"'")
    return s

# ==========================================
# 1. 頁面基本設定
# ==========================================
st.set_page_config(page_title="Sequential Circuit Design", layout="wide")
st.title("Sequential Circuit Design Automation System")
st.markdown("**設計者：游哲煒 (學號：1130510)**") 
st.divider()

# ==========================================
# 2. 左側：輸入控制區
# ==========================================
col_left, col_right = st.columns([1, 2])

with col_left:
    st.header("Inputs")
    st.markdown("### 1. MODEL TYPE")
    model_type = st.radio("Select Model", ["Mealy Model", "Moore Model"], label_visibility="collapsed")
    
    st.markdown("### 2. FLIP-FLOP TYPE")
    ff_type = st.radio("Select Flip-Flop", ["JK Flip-Flop", "D Flip-Flop", "T Flip-Flop"], label_visibility="collapsed")
    
    st.markdown("### 3. STATE TABLE INPUT")
    st.info("目前使用預設的測試狀態表進行計算")
    generate_btn = st.button("GENERATE", type="primary", use_container_width=True)

# ==========================================
# 3. 右側：輸出結果區 
# ==========================================
with col_right:
    st.header("Outputs")
    tab1, tab2 = st.tabs(["OUTPUT 1: EQUATIONS & K-MAP", "OUTPUT 2: CIRCUIT DIAGRAM"])
    
    # --- Output 1: 方程式與卡諾圖 ---
    with tab1:
        st.subheader("Flip-Flop Input Equations (Simplified)")
        
        if generate_btn:
            data = {
                'Present_State': ['A', 'A', 'B', 'B', 'C', 'C'],
                'Input_X': [0, 1, 0, 1, 0, 1],
                'Next_State': ['A', 'B', 'C', 'A', 'A', 'C'],
                'Output_Z': [0, 0, 1, 0, 1, 1]
            }
            df = pd.DataFrame(data)
            
            state_mapping_Q1 = {'A': 0, 'B': 0, 'C': 1}
            state_mapping_Q0 = {'A': 0, 'B': 1, 'C': 0}
            df['Q1'] = df['Present_State'].map(state_mapping_Q1)
            df['Q0'] = df['Present_State'].map(state_mapping_Q0)
            df['Q1_next'] = df['Next_State'].map(state_mapping_Q1)
            df['Q0_next'] = df['Next_State'].map(state_mapping_Q0)
            
            Q1, Q0, X = sympy.symbols('Q1 Q0 X')
            
            col_eq, col_kmap = st.columns(2)
            
            with col_eq:
                if ff_type == "D Flip-Flop":
                    df['D1'] = df['Q1_next']
                    df['D0'] = df['Q0_next']
                    d1_minterms = df[df['D1'] == 1][['Q1', 'Q0', 'Input_X']].values.tolist()
                    d0_minterms = df[df['D0'] == 1][['Q1', 'Q0', 'Input_X']].values.tolist()
                    
                    D1_eq = SOPform([Q1, Q0, X], d1_minterms)
                    D0_eq = SOPform([Q1, Q0, X], d0_minterms)
                    
                    st.success("✅ D-FF 方程式化簡完成！")
                    st.latex(rf"D_1 = {format_logic_eq(D1_eq)}")
                    st.latex(rf"D_0 = {format_logic_eq(D0_eq)}")
                    
                elif ff_type == "JK Flip-Flop":
                    def get_jk(q, q_next):
                        if q == 0 and q_next == 0: return (0, -1)
                        if q == 0 and q_next == 1: return (1, -1)
                        if q == 1 and q_next == 0: return (-1, 1)
                        if q == 1 and q_next == 1: return (-1, 0)

                    df[['J1', 'K1']] = df.apply(lambda row: pd.Series(get_jk(row['Q1'], row['Q1_next'])), axis=1)
                    df[['J0', 'K0']] = df.apply(lambda row: pd.Series(get_jk(row['Q0'], row['Q0_next'])), axis=1)

                    def get_m_dc(col):
                        return df[df[col] == 1][['Q1', 'Q0', 'Input_X']].values.tolist(), df[df[col] == -1][['Q1', 'Q0', 'Input_X']].values.tolist()

                    j1_m, j1_dc = get_m_dc('J1')
                    k1_m, k1_dc = get_m_dc('K1')
                    j0_m, j0_dc = get_m_dc('J0')
                    k0_m, k0_dc = get_m_dc('K0')

                    J1_eq = SOPform([Q1, Q0, X], j1_m, dontcares=j1_dc)
                    K1_eq = SOPform([Q1, Q0, X], k1_m, dontcares=k1_dc)
                    J0_eq = SOPform([Q1, Q0, X], j0_m, dontcares=j0_dc)
                    K0_eq = SOPform([Q1, Q0, X], k0_m, dontcares=k0_dc)

                    st.success("✅ JK-FF 方程式化簡完成！")
                    st.latex(rf"J_1 = {format_logic_eq(J1_eq)}")
                    st.latex(rf"K_1 = {format_logic_eq(K1_eq)}")
                    st.latex(rf"J_0 = {format_logic_eq(J0_eq)}")
                    st.latex(rf"K_0 = {format_logic_eq(K0_eq)}")
            
            with col_kmap:
                st.markdown("#### K-Map (Example for Q1)")
                st.markdown("""
                | $Q_1$ \ $Q_0X$ | 00 | 01 | 11 | 10 |
                |---|---|---|---|---|
                | **0** | 0 | 1 | X | X |
                | **1** | 0 | 1 | 0 | 0 |
                """)
                
            st.divider()
            st.markdown("#### Output Equation")
            z_minterms = df[df['Output_Z'] == 1][['Q1', 'Q0', 'Input_X']].values.tolist()
            Z_eq = SOPform([Q1, Q0, X], z_minterms)
            st.latex(rf"Z = {format_logic_eq(Z_eq)}")

      # --- Output 2: 電路圖 (手動渲染修正版) ---
    with tab2:
        st.subheader("Sequential Circuit Diagram")
        if generate_btn:
            with st.spinner('繪製標準邏輯電路圖中...'):
                # 1. 建立畫布 (不使用 with，讓我們手動控制渲染)
                d = schemdraw.Drawing(show=False)
                d.config(unit=2, fontsize=12)
                
                if ff_type == "D Flip-Flop":
                    ff1 = elm.DFlipFlop().at((4, 0)).label('Q1', 'top')
                    d.add(ff1)
                    ff0 = elm.DFlipFlop().at((10, 0)).label('Q0', 'top')
                    d.add(ff0)
                    
                    d.add(logic.Line().left(d.unit*1.5).at(ff1.CLK).label('CLK', 'left'))
                    d.add(logic.Line().down(d.unit).at(ff0.CLK))
                    d.add(logic.Line().left(d.unit*3.5))
                    d.add(logic.Line().up(d.unit))
                    
                    and_gate = logic.And().at((1, 1)).right().label("D1 Logic", "top")
                    d.add(and_gate)
                    or_gate = logic.Or().at((7, -2)).right().label("D0 Logic", "top")
                    d.add(or_gate)
                    
                    d.add(logic.Wire('|-').at(and_gate.out).to(ff1.D))
                    d.add(logic.Wire('|-').at(or_gate.out).to(ff0.D))
                    
                elif ff_type == "JK Flip-Flop":
                    ff1 = elm.JKFlipFlop().at((4, 0)).label('Q1', 'top')
                    d.add(ff1)
                    ff0 = elm.JKFlipFlop().at((10, 0)).label('Q0', 'top')
                    d.add(ff0)
                    
                    d.add(logic.Line().left(d.unit*1.5).at(ff1.CLK).label('CLK', 'left'))
                    d.add(logic.Line().down(d.unit).at(ff0.CLK))
                    d.add(logic.Line().left(d.unit*3.5))
                    d.add(logic.Line().up(d.unit))
                    
                    and_gate = logic.And().at((1, 1)).right().label("J1 Logic", "top")
                    d.add(and_gate)
                    or_gate = logic.Or().at((7, -2)).right().label("K0 Logic", "top")
                    d.add(or_gate)
                    
                    d.add(logic.Wire('|-').at(and_gate.out).to(ff1.J))
                    d.add(logic.Wire('|-').at(or_gate.out).to(ff0.K))
                    
                # 2. 手動觸發繪圖，並明確將 Figure 交給 Streamlit
                drawing_result = d.draw()
                st.pyplot(drawing_result.fig)