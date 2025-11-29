import streamlit as st
import pandas as pd
import duckdb
import plotly.express as px
import os
from dotenv import load_dotenv

##############################################
# PAGE SETUP
##############################################
st.set_page_config(
    page_title="📦 Dashboard HPP Full Costing",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📦 Dashboard Perhitungan HPP")
st.caption("Prototype v1.0 - Full Costing, Auto Commentary & AI Chat Mode")

##############################################
# LOAD API KEY GROQ (opsional)
##############################################
load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if GROQ_API_KEY:
    from groq import Groq
    client = Groq(api_key=GROQ_API_KEY)
else:
    client = None


##############################################
# AI COMMENTARY FUNCTION
##############################################
def generate_ai_commentary(hpp_df: pd.DataFrame) -> str:
    if not client:
        return "⚠️ AI Commentary tidak aktif (API Key belum diatur)."

    data_text = hpp_df.to_string(index=False)

    prompt = f"""
    Berikut adalah data HPP per produk:

    {data_text}

    Buat analisis singkat dalam bahasa Indonesia:
    - Produk dengan HPP tertinggi dan alasannya
    - Produk dengan HPP terendah
    - Saran efisiensi biaya produksi
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"❌ Error AI Commentary: {e}"


##############################################
# UPLOAD AREA
##############################################
uploaded_file = st.file_uploader("📂 Upload data HPP (Excel/CSV)", type=["xlsx", "xls", "csv"])

if uploaded_file:

    if uploaded_file.name.endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    st.subheader("📜 Data HPP (Preview)")
    st.dataframe(df.head())

    # Cek kolom wajib
    required_columns = ["Produk", "Biaya_Bahan", "TKL", "BOP", "Jumlah_Produksi"]

    if all(col in df.columns for col in required_columns):

        ##############################################
        # HITUNG HPP FULL COSTING
        ##############################################
        st.subheader("🧮 Perhitungan HPP Full Costing")

        query = """
        SELECT
            Produk,
            SUM(Biaya_Bahan) AS Bahan,
            SUM(TKL) AS TenagaKerja,
            SUM(BOP) AS Overhead,
            SUM(Jumlah_Produksi) AS Unit,
            (SUM(Biaya_Bahan) + SUM(TKL) + SUM(BOP)) AS Total_Biaya,
            (SUM(Biaya_Bahan) + SUM(TKL) + SUM(BOP)) / SUM(Jumlah_Produksi) AS HPP
        FROM df
        GROUP BY Produk
        ORDER BY HPP DESC
        """

        hpp_df = duckdb.sql(query).df()

        st.dataframe(hpp_df)

        ##############################################
        # GRAFIK HPP
        ##############################################
        st.subheader("📈 Grafik HPP per Produk")

        fig = px.bar(
            hpp_df,
            x="Produk",
            y="HPP",
            title="HPP per Produk",
            text_auto=True
        )
        st.plotly_chart(fig, use_container_width=True)

        ##############################################
        # RULE-BASED COMMENTARY
        ##############################################
        st.subheader("📝 Auto Commentary (Rule-based)")

        highest = hpp_df.iloc[0]
        lowest = hpp_df.iloc[-1]

        rule_comment = f"""
        🔍 **Insight HPP**  
        - Produk dengan HPP tertinggi: **{highest['Produk']}** (Rp {highest['HPP']:.0f})  
        - Produk dengan HPP terendah: **{lowest['Produk']}** (Rp {lowest['HPP']:.0f})  
        - Selisih HPP tertinggi & terendah: **Rp {highest['HPP'] - lowest['HPP']:.0f}**  
        """
        st.markdown(rule_comment)

        ##############################################
        # AI COMMENTARY
        ##############################################
        st.subheader("🤖 AI Commentary")
        ai_result = generate_ai_commentary(hpp_df)
        st.write(ai_result)

        ##############################################
        # AI CHAT MODE
        ##############################################
        st.subheader("💬 Chat dengan AI Analis HPP")

        if "chat_history" not in st.session_state:
            st.session_state.chat_history = [
                {"role": "system", "content": "Anda adalah analis HPP profesional."},
                {"role": "assistant", "content": ai_result}
            ]

        # Tampilkan chat history
        for msg in st.session_state.chat_history:
            st.chat_message(msg["role"]).write(msg["content"])

        # Input user
        if question := st.chat_input("Tanyakan sesuatu..."):
            st.session_state.chat_history.append({"role": "user", "content": question})
            st.chat_message("user").write(question)

            try:
                response = client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=st.session_state.chat_history,
                    temperature=0.7
                )
                answer = response.choices[0].message.content
                st.session_state.chat_history.append({"role": "assistant", "content": answer})
                st.chat_message("assistant").write(answer)

            except Exception as e:
                st.error(f"❌ Error AI Chat: {e}")

    else:
        st.error(f"❗ File harus memiliki kolom: {required_columns}")

else:
    st.info("⬆️ Upload file HPP untuk menampilkan dashboard.")
