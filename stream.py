import streamlit as st
import google.generativeai as genai
import re
import pypdf
import io
from PIL import Image, ImageDraw, ImageFont
import textwrap
import os
import itertools
import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
import pandas as pd
import json
from datetime import datetime
import pandas as pd

st.set_page_config(
    page_title="Health Misinformation Detector",
    layout="wide",
    initial_sidebar_state="expanded",
)

if "analysis_history" not in st.session_state:
    st.session_state.analysis_history = []
if "feedback_data" not in st.session_state:
    st.session_state.feedback_data = []
if "language" not in st.session_state:
    st.session_state.language = "English"


def load_persistent_data():
    try:
        if os.path.exists("analysis_history.json"):
            with open("analysis_history.json", "r") as f:
                data = json.load(f)
                st.session_state.analysis_history = data.get("analysis_history", [])
                st.session_state.feedback_data = data.get("feedback_data", [])
    except Exception as e:
        st.session_state.analysis_history = []
        st.session_state.feedback_data = []


def save_persistent_data():
    try:
        data = {
            "analysis_history": st.session_state.analysis_history,
            "feedback_data": st.session_state.feedback_data,
        }
        with open("analysis_history.json", "w") as f:
            json.dump(data, f)
    except Exception as e:
        pass


load_persistent_data()

st.markdown(
    """
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }
    
    .main-header h1 {
        color: white !important;
        font-size: 2.5rem;
        font-weight: 700;
        margin: 0;
    }
    
    .main-header p {
        color: rgba(255, 255, 255, 0.9);
        font-size: 1.1rem;
        margin: 0.5rem 0 0 0;
    }
    
    .claim-card {
        background: #f3f7fa;
        border-left: 4px solid #3182ce;
        color: #222;
        padding: 1.5rem;
        border-radius: 8px;
        margin: 2rem 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.06);
        font-size: 1.05rem;
        font-family: 'Segoe UI', 'Arial', sans-serif;
    }
    
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        padding: 0.75rem 2rem;
        border-radius: 25px;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0,0,0,0.2);
    }
    
    .file-uploader {
        border: 2px dashed #667eea;
        border-radius: 10px;
        padding: 2rem;
        text-align: center;
        background: #f8f9ff;
    }
    
    .stats-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 10px;
        text-align: center;
        margin: 1rem 0;
    }
    
    .news-card {
        background: #f8f9fa;
        border: 1px solid #e9ecef;
        border-radius: 8px;
        padding: 1rem;
        margin: 0.5rem 0;
    }
</style>
""",
    unsafe_allow_html=True,
)

api_key = None
model = None


def initialize_gemini():
    """Initialize Gemini API when needed"""
    global api_key, model
    if api_key is None:
        try:
            api_key = st.secrets["GEMINI_API_KEY"]
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel("gemini-1.5-flash")
            return True
        except Exception as e:
            st.error(
                "⚠️ API Key not found! Please add your Gemini API key in the Streamlit secrets."
            )
            st.info(
                "Go to Settings → Secrets and add: GEMINI_API_KEY = 'your-api-key-here'"
            )
            return False
    return True


translations = {
    "English": {
        "title": "Health Misinformation Detector",
        "subtitle": "AI-powered tool to identify and debunk health-related misinformation using reliable medical sources",
        "input_label": "Enter a health-related article snippet:",
        "placeholder": "Paste your health article or medical claim here...",
        "upload_label": "Or Upload a File",
        "analyze_button": "Analyze for Misinformation",
        "no_input_warning": "Please enter an article or upload a file to check for misinformation.",
        "analysis_complete": "Analysis Complete! Here are the results:",
        "no_misinfo": "No misinformation detected. This content appears to be accurate based on current medical knowledge.",
        "original_content": "Original Content",
        "highlighted_content": "Original Content with Highlighting",
        "green_highlights": "Green highlights: Correct/accurate information",
        "red_highlights": "Red highlights: Misinformation claims",
        "detected_claims": "Detected Misinformation Claims",
        "generate_poster": "Generate Educational Poster",
        "poster_description": "Create a professional poster to help spread awareness about the detected misinformation.",
        "generate_poster_button": "Generate Poster Design",
        "poster_generated": "Poster generated successfully! You can download it and share on social media.",
        "fact_check_header": "Real-Time Fact-Check Search",
        "fact_check_input": "Enter a health claim to fact-check:",
        "fact_check_placeholder": "e.g. Drinking bleach cures COVID-19",
        "search_button": "Search Trusted Sources",
        "no_query_warning": "Please enter a health claim to search.",
        "finding_articles": "Gemini AI is finding reputable articles...",
        "relevant_articles": "Relevant articles from trusted sources:",
        "dashboard_title": "📊 Analysis Dashboard",
        "total_analyses": "Total Analyses",
        "misinfo_detected": "Misinformation Detected",
        "accuracy_rate": "Accuracy Rate",
        "export_results": "Export Results",
        "health_news": "🏥 Latest Health News",
        "feedback_title": "💬 Feedback & Suggestions",
        "language_selector": "🌐 Language",
        "advanced_options": "⚙️ Advanced Options",
    },
    "Spanish": {
        "title": "Detector de Desinformación de Salud",
        "subtitle": "Herramienta impulsada por IA para identificar y desmentir desinformación relacionada con la salud usando fuentes médicas confiables",
        "input_label": "Ingrese un fragmento de artículo de salud:",
        "placeholder": "Pegue su artículo de salud o declaración médica aquí...",
        "upload_label": "O Subir un Archivo",
        "analyze_button": "Analizar Desinformación",
        "no_input_warning": "Por favor ingrese un artículo o suba un archivo para verificar desinformación.",
        "analysis_complete": "¡Análisis Completado! Aquí están los resultados:",
        "no_misinfo": "No se detectó desinformación. Este contenido parece ser preciso según el conocimiento médico actual.",
        "original_content": "Contenido Original",
        "highlighted_content": "Contenido Original con Resaltado",
        "green_highlights": "Resaltado verde: Información correcta/precisa",
        "red_highlights": "Resaltado rojo: Declaraciones de desinformación",
        "detected_claims": "Declaraciones de Desinformación Detectadas",
        "generate_poster": "Generar Póster Educativo",
        "poster_description": "Crear un póster profesional para ayudar a difundir conciencia sobre la desinformación detectada.",
        "generate_poster_button": "Generar Diseño de Póster",
        "poster_generated": "¡Póster generado exitosamente! Puede descargarlo y compartirlo en redes sociales.",
        "fact_check_header": "Búsqueda de Verificación de Hechos en Tiempo Real",
        "fact_check_input": "Ingrese una declaración de salud para verificar:",
        "fact_check_placeholder": "ej. Beber lejía cura COVID-19",
        "search_button": "Buscar Fuentes Confiables",
        "no_query_warning": "Por favor ingrese una declaración de salud para buscar.",
        "finding_articles": "Gemini AI está encontrando artículos reputados...",
        "relevant_articles": "Artículos relevantes de fuentes confiables:",
        "dashboard_title": "📊 Panel de Análisis",
        "total_analyses": "Análisis Totales",
        "misinfo_detected": "Desinformación Detectada",
        "accuracy_rate": "Tasa de Precisión",
        "export_results": "Exportar Resultados",
        "health_news": "🏥 Últimas Noticias de Salud",
        "feedback_title": "💬 Comentarios y Sugerencias",
        "language_selector": "🌐 Idioma",
        "advanced_options": "⚙️ Opciones Avanzadas",
    },
}


def get_text(key):
    """Get translated text based on current language"""
    return translations[st.session_state.language].get(key, key)


def extract_text_from_pdf(pdf_file):
    try:
        pdf_reader = pypdf.PdfReader(io.BytesIO(pdf_file.read()))
        text = ""
        for page in pdf_reader.pages:
            text += page.extract_text() + "\n"
        return text
    except Exception as e:
        st.error(f"Error reading PDF: {e}")
        return None


def generate_poster_image(claims, title="Health Misinformation Alert"):
    min_height = 900
    base_height = 320
    claim_heights = []
    for claim, reason, source in claims:
        claim_lines = textwrap.wrap(claim.strip(), width=60)
        claim_text_height = len(claim_lines) * 28 + 10
        reason_lines = textwrap.wrap(reason.strip(), width=60)
        reason_text_height = len(reason_lines) * 24 + 30
        source_lines = textwrap.wrap(source.strip(), width=60)
        source_text_height = len(source_lines) * 22 + 30
        box_height = (
            40
            + claim_text_height
            + 20
            + reason_text_height
            + 20
            + source_text_height
            + 30
        )
        claim_heights.append(box_height + 30)
    claims_total_height = sum(claim_heights)
    footer_height = 140
    more_claims_height = 40 if len(claims) > 3 else 0
    poster_height = (
        base_height + sum(claim_heights[:3]) + more_claims_height + footer_height
    )
    poster_height = max(poster_height, min_height)
    width = 1200
    image = Image.new("RGB", (width, poster_height), color="#ffffff")
    draw = ImageDraw.Draw(image)

    try:
        title_font = ImageFont.truetype("arial.ttf", 56)
        subtitle_font = ImageFont.truetype("arial.ttf", 28)
        claim_num_font = ImageFont.truetype("arialbd.ttf", 28)
        claim_text_font = ImageFont.truetype("arial.ttf", 22)
        section_header_font = ImageFont.truetype("arialbd.ttf", 20)
        body_font = ImageFont.truetype("arial.ttf", 18)
        small_font = ImageFont.truetype("arial.ttf", 15)
    except:
        title_font = ImageFont.load_default()
        subtitle_font = ImageFont.load_default()
        claim_num_font = ImageFont.load_default()
        claim_text_font = ImageFont.load_default()
        section_header_font = ImageFont.load_default()
        body_font = ImageFont.load_default()
        small_font = ImageFont.load_default()

    header_height = 180
    for y in range(header_height):
        ratio = y / header_height
        r = int(102 + (118 - 102) * ratio)
        g = int(126 + (75 - 126) * ratio)
        b = int(234 + (162 - 234) * ratio)
        draw.line([(0, y), (width, y)], fill=(r, g, b))

    title_bbox = draw.textbbox((0, 0), title, font=title_font)
    title_x = (width - (title_bbox[2] - title_bbox[0])) // 2
    draw.text((title_x + 3, 43), title, fill=(80, 80, 80), font=title_font)
    draw.text((title_x, 40), title, fill="white", font=title_font)
    subtitle = "Fact-Check Your Health Information"
    subtitle_bbox = draw.textbbox((0, 0), subtitle, font=subtitle_font)
    subtitle_x = (width - (subtitle_bbox[2] - subtitle_bbox[0])) // 2
    draw.text((subtitle_x, 120), subtitle, fill="white", font=subtitle_font)

    warning_y = 200
    warning_box_width = width - 120
    warning_box_height = 60
    draw.rectangle(
        [60, warning_y, 60 + warning_box_width, warning_y + warning_box_height],
        fill="#fff3cd",
        outline="#ffc107",
        width=2,
    )
    icon_x, icon_y = 80, warning_y + 12
    triangle_center_x = icon_x + 15
    triangle_center_y = icon_y + 13
    draw.polygon(
        [(icon_x, icon_y), (icon_x + 30, icon_y), (icon_x + 15, icon_y + 26)],
        fill="#dc3545",
    )
    draw.text(
        (triangle_center_x - 7, triangle_center_y - 13),
        "!",
        fill="white",
        font=section_header_font,
    )
    warning_text = "MISINFORMATION DETECTED"
    draw.text(
        (130, warning_y + 18), warning_text, fill="#856404", font=section_header_font
    )

    y_position = warning_y + warning_box_height + 30
    max_claims = min(3, len(claims))
    for i, (claim, reason, source) in enumerate(claims[:max_claims]):
        box_width = width - 120
        claim_lines = textwrap.wrap(claim.strip(), width=60)
        claim_text_height = len(claim_lines) * 28 + 10
        reason_lines = textwrap.wrap(reason.strip(), width=60)
        reason_text_height = len(reason_lines) * 24 + 30
        source_lines = textwrap.wrap(source.strip(), width=60)
        source_text_height = len(source_lines) * 22 + 30
        box_height = (
            40
            + claim_text_height
            + 20
            + reason_text_height
            + 20
            + source_text_height
            + 30
        )
        draw.rectangle(
            [60, y_position, 60 + box_width, y_position + box_height],
            fill="#f8f9fa",
            outline="#b0b0b0",
            width=2,
        )
        draw.text(
            (80, y_position + 18), f"CLAIM #{i+1}", fill="#3b4cca", font=claim_num_font
        )
        cy = y_position + 60
        for line in claim_lines:
            draw.text((80, cy), line, fill="#222", font=claim_text_font)
            cy += 28
        reason_box_y = cy + 10
        reason_box_height = reason_text_height
        draw.rectangle(
            [80, reason_box_y, 80 + box_width - 40, reason_box_y + reason_box_height],
            fill="#dc3545",
            outline=None,
        )
        draw.text(
            (90, reason_box_y + 6),
            "WHY IT'S PROBLEMATIC:",
            fill="white",
            font=section_header_font,
        )
        ry = reason_box_y + 32
        for line in reason_lines:
            draw.text((90, ry), line, fill="white", font=body_font)
            ry += 24
        source_box_y = reason_box_y + reason_box_height + 10
        source_box_height = source_text_height
        draw.rectangle(
            [80, source_box_y, 80 + box_width - 40, source_box_y + source_box_height],
            fill="white",
            outline=None,
        )
        draw.rectangle(
            [80, source_box_y, 90, source_box_y + source_box_height],
            fill="#28a745",
            outline=None,
        )
        draw.text(
            (100, source_box_y + 6),
            "RELIABLE SOURCE:",
            fill="#28a745",
            font=section_header_font,
        )
        sy = source_box_y + 32
        for line in source_lines:
            draw.text((100, sy), line, fill="#222", font=body_font)
            sy += 22
        y_position += box_height + 30
    if len(claims) > 3:
        more_text = f"+{len(claims)-3} more claims not shown"
        more_bbox = draw.textbbox((0, 0), more_text, font=body_font)
        more_x = (width - (more_bbox[2] - more_bbox[0])) // 2
        draw.text((more_x, y_position + 10), more_text, fill="#b71c1c", font=body_font)
    footer_y = poster_height - footer_height
    draw.rectangle([0, footer_y, width, poster_height], fill="#667eea")
    footer_text = "Always verify health information with reliable sources:"
    footer_bbox = draw.textbbox((0, 0), footer_text, font=body_font)
    footer_x = (width - (footer_bbox[2] - footer_bbox[0])) // 2
    draw.text((footer_x, footer_y + 20), footer_text, fill="white", font=body_font)
    sources_text = "WHO • CDC • NIH"
    sources_bbox = draw.textbbox((0, 0), sources_text, font=subtitle_font)
    sources_x = (width - (sources_bbox[2] - sources_bbox[0])) // 2
    draw.text(
        (sources_x, footer_y + 50), sources_text, fill="white", font=subtitle_font
    )
    cta_text = "Share this to help others stay informed!"
    cta_bbox = draw.textbbox((0, 0), cta_text, font=section_header_font)
    cta_x = (width - (cta_bbox[2] - cta_bbox[0])) // 2
    draw.text((cta_x, footer_y + 90), cta_text, fill="white", font=section_header_font)
    return image


def parse_claims(result):
    pattern = r"- Incorrect Text: (.+?)\n- Reason: (.+?)\n- Reliable Source: (.+?)(?=\n- Incorrect Text:|$)"
    matches = re.findall(pattern, result, re.DOTALL)
    claims = []
    for claim, reason, source in matches:
        if "\u2022" in claim or "\n- Incorrect Text:" in claim or "\n•" in claim:
            subclaims = re.split(r"\n\s*[-•]\s*Incorrect Text:", claim)
            subreasons = re.split(r"\n\s*[-•]\s*Reason:", reason)
            subsources = re.split(r"\n\s*[-•]\s*Reliable Source:", source)
            subclaims = [s.strip('"\n•- ') for s in subclaims if s.strip()]
            subreasons = [s.strip('"\n•- ') for s in subreasons if s.strip()]
            subsources = [s.strip('"\n•- ') for s in subsources if s.strip()]
            for c, r, s in itertools.zip_longest(
                subclaims, subreasons, subsources, fillvalue=""
            ):
                claims.append((c, r, s))
        else:
            claims.append((claim.strip(), reason.strip(), source.strip()))
    return claims


def get_health_news():
    """Get latest health news from reliable sources"""
    try:
        news_items = [
            {
                "title": "WHO Updates COVID-19 Guidelines",
                "source": "World Health Organization",
                "date": "2024-01-15",
                "url": "https://www.who.int/news-room/fact-sheets/detail/coronavirus-disease-(covid-19)",
            },
            {
                "title": "CDC Releases New Vaccine Recommendations",
                "source": "Centers for Disease Control",
                "date": "2024-01-14",
                "url": "https://www.cdc.gov/vaccines/index.html",
            },
            {
                "title": "NIH Study on Long COVID Symptoms",
                "source": "National Institutes of Health",
                "date": "2024-01-13",
                "url": "https://www.nih.gov/news-events/news-releases",
            },
        ]
        return news_items
    except Exception as e:
        st.error(f"Error fetching news: {e}")
        return []


st.sidebar.header("🔧 Settings & Features")

st.sidebar.subheader(get_text("language_selector"))
language = st.sidebar.selectbox(
    "Select Language",
    ["English", "Spanish"],
    index=0 if st.session_state.language == "English" else 1,
    key="language_selector",
)
if language != st.session_state.language:
    st.session_state.language = language
    st.rerun()

st.sidebar.subheader(get_text("dashboard_title"))
col1, col2 = st.sidebar.columns(2)
with col1:
    st.metric(get_text("total_analyses"), len(st.session_state.analysis_history))
with col2:
    misinfo_count = sum(
        1
        for analysis in st.session_state.analysis_history
        if analysis.get("has_misinfo", False)
    )
    st.metric(get_text("misinfo_detected"), misinfo_count)

if st.session_state.analysis_history:
    accuracy_rate = (
        (len(st.session_state.analysis_history) - misinfo_count)
        / len(st.session_state.analysis_history)
    ) * 100
    st.sidebar.metric(get_text("accuracy_rate"), f"{accuracy_rate:.1f}%")

st.sidebar.subheader("📋 Analysis History")

if st.session_state.analysis_history:
    recent_analyses = st.session_state.analysis_history[-10:]
    for i, analysis in enumerate(reversed(recent_analyses)):
        timestamp = datetime.fromisoformat(analysis["timestamp"]).strftime(
            "%m/%d %H:%M"
        )
        status = (
            "🔴 Misinfo Detected" if analysis.get("has_misinfo", False) else "✅ Clean"
        )

        with st.sidebar.expander(f"{timestamp} - {status}", expanded=False):
            st.write(f"**Input Length:** {analysis.get('input_length', 0)} characters")
            st.write(f"**Claims Found:** {analysis.get('claims_count', 0)}")
            st.write(f"**Depth:** {analysis.get('analysis_depth', 'Standard')}")
            st.write(f"**Confidence:** {analysis.get('confidence_threshold', 0.7):.1f}")

            if st.button(f"View Details", key=f"view_analysis_{i}"):
                st.session_state.selected_analysis = analysis
else:
    st.sidebar.info("No analyses yet. Run your first analysis to see history here!")

    st.sidebar.subheader(get_text("export_results"))
    if st.sidebar.button("Export to CSV", key="export_csv"):
        df = pd.DataFrame(st.session_state.analysis_history)
        csv = df.to_csv(index=False)
        st.sidebar.download_button(
            label="Download CSV",
            data=csv,
            file_name=f"health_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv",
            key="download_csv",
        )

st.sidebar.subheader(get_text("health_news"))
news_items = get_health_news()
for item in news_items:
    st.sidebar.markdown(
        f"""
    <div style="background: linear-gradient(90deg, #e3f0ff 0%, #f8f9fa 100%); border-radius: 12px; box-shadow: 0 2px 8px rgba(102,126,234,0.08); padding: 1.2rem 1.2rem 0.8rem 1.2rem; margin-bottom: 1.2rem; border: 1px solid #d1e3fa;">
        <div style="font-weight:700; font-size:1.1rem; color:#2d3a4a; margin-bottom:0.2rem;">{item['title']}</div>
        <div style="font-size:0.95rem; color:#4a5a6a; margin-bottom:0.5rem;">{item['source']} • {item['date']}</div>
        <a href="{item['url']}" target="_blank" style="color:#2563eb; font-weight:600; text-decoration:none;">Read more</a>
    </div>
    """,
        unsafe_allow_html=True,
    )

st.sidebar.subheader(get_text("feedback_title"))
feedback = st.sidebar.text_area("Share your feedback:", height=100, key="feedback_text")
if st.sidebar.button("Submit Feedback", key="submit_feedback"):
    if feedback.strip():
        st.session_state.feedback_data.append(
            {"feedback": feedback, "timestamp": datetime.now().isoformat()}
        )
        save_persistent_data()
        st.sidebar.success("Thank you for your feedback!")

st.markdown(
    f"""
<div class="main-header">
    <h1>{get_text('title')}</h1>
    <p>{get_text('subtitle')}</p>
</div>
""",
    unsafe_allow_html=True,
)

with st.expander(get_text("advanced_options")):
    col1, col2 = st.columns(2)
    with col1:
        analysis_depth = st.selectbox(
            "Analysis Depth",
            ["Standard", "Detailed", "Comprehensive"],
            help="Choose how thorough the analysis should be",
            key="analysis_depth",
        )
        confidence_threshold = st.slider(
            "Confidence Threshold",
            min_value=0.0,
            max_value=1.0,
            value=0.7,
            step=0.1,
            help="Minimum confidence level for flagging misinformation",
            key="confidence_threshold",
        )
    with col2:
        include_sources = st.checkbox(
            "Include Source Links", value=True, key="include_sources"
        )
        generate_summary = st.checkbox(
            "Generate Summary", value=True, key="generate_summary"
        )
        save_to_history = st.checkbox(
            "Save to Analysis History", value=True, key="save_to_history"
        )

st.markdown(f"### {get_text('input_label')}")

col1, col2 = st.columns([2, 1])

with col1:
    article_input = st.text_area(
        get_text("input_label"), height=200, placeholder=get_text("placeholder")
    )

with col2:
    st.markdown(f"### {get_text('upload_label')}")
    uploaded_file = st.file_uploader(
        "Choose a text or PDF file:",
        type=["txt", "pdf"],
        help="Upload a .txt or .pdf file containing the article",
    )

file_content = None
if uploaded_file is not None:
    if uploaded_file.type == "application/pdf":
        file_content = extract_text_from_pdf(uploaded_file)
        if file_content:
            st.success(f"Successfully extracted text from PDF: {uploaded_file.name}")
    else:
        file_content = uploaded_file.read().decode("utf-8")

input_text = file_content if file_content else article_input

if st.button(get_text("analyze_button"), use_container_width=True):
    if not input_text or input_text.strip() == "":
        st.warning(get_text("no_input_warning"))
    else:
        if not initialize_gemini():
            st.stop()

        with st.spinner("Gemini AI is analyzing your content..."):
            depth_instructions = {
                "Standard": "Provide a standard analysis with key misinformation claims. Focus on the most obvious and harmful misinformation.",
                "Detailed": "Provide a detailed analysis with explanations and context. Include moderate-level concerns and provide more detailed explanations.",
                "Comprehensive": "Provide a comprehensive analysis with multiple perspectives and detailed explanations. Include even minor concerns and provide extensive context and explanations.",
            }

            confidence_instructions = {
                0.0: "Be very permissive - only flag claims that are clearly and definitively false.",
                0.3: "Be somewhat permissive - flag claims that are likely false or misleading.",
                0.5: "Use balanced judgment - flag claims that appear to be false or misleading.",
                0.7: "Be somewhat strict - flag claims that are probably false or misleading.",
                0.9: "Be very strict - flag claims that are possibly false or misleading.",
                1.0: "Be extremely strict - flag any claims that could potentially be misleading.",
            }

            confidence_instruction = confidence_instructions.get(
                confidence_threshold,
                confidence_instructions[0.7],
            )

            source_instruction = (
                "Include detailed source information with titles and URLs."
                if include_sources
                else "Mention reliable sources but focus on the analysis."
            )

            summary_instruction = (
                "Provide a brief summary of the overall assessment at the end."
                if generate_summary
                else ""
            )

            prompt = f"""
You are a healthcare misinformation detection AI with {analysis_depth.lower()} analysis capabilities.
Review this article snippet:
\"\"\"{input_text}\"\"\"

{depth_instructions.get(analysis_depth, "Provide a standard analysis with key misinformation claims.")}

{confidence_instruction}

IMPORTANT: Analyze the text sentence by sentence and identify EACH separate misleading claim. Do NOT combine multiple claims into one. Each sentence or distinct claim should be treated as a separate entry.

For each potentially misleading, false, or harmful claim:
1. Provide the **exact** misleading phrase or sentence (as it appears).
2. Explain why it is problematic (be specific and concise).
3. {source_instruction}

Respond clearly in this format for EACH separate claim:
- Incorrect Text: [exact text from article]
- Reason: [explanation based on analysis depth]
- Reliable Source: [source information based on include_sources setting]

If the same claim appears multiple times, only list it once.
If no misinformation is detected, just respond: 'No misinformation detected.'

{summary_instruction}
"""
            try:
                response = model.generate_content(prompt)
                result = response.text

                st.success(get_text("analysis_complete"))

                st.info(
                    f"📊 Analysis Settings: {analysis_depth} depth, {confidence_threshold:.1f} confidence threshold"
                )

                if save_to_history:
                    analysis_record = {
                        "timestamp": datetime.now().isoformat(),
                        "input_length": len(input_text),
                        "has_misinfo": "No misinformation detected" not in result,
                        "claims_count": (
                            len(parse_claims(result))
                            if "No misinformation detected" not in result
                            else 0
                        ),
                        "analysis_depth": analysis_depth,
                        "confidence_threshold": confidence_threshold,
                        "include_sources": include_sources,
                        "generate_summary": generate_summary,
                    }
                    st.session_state.analysis_history.append(analysis_record)
                    save_persistent_data()

                if "No misinformation detected" in result:
                    st.success(get_text("no_misinfo"))

                    st.markdown(f"### {get_text('original_content')}")
                    st.write(input_text)
                else:
                    claims = parse_claims(result)
                    st.session_state["misinfo_claims"] = claims
                    st.session_state["input_text"] = input_text

                    highlighted_text = input_text

                    sorted_claims = sorted(
                        claims, key=lambda x: len(x[0]), reverse=True
                    )

                    highlight_spans = []

                    for claim, _, _ in sorted_claims:
                        claim_clean = claim.strip('"""').strip()
                        if not claim_clean:
                            continue

                        pattern = re.escape(claim_clean)
                        matches = list(re.finditer(pattern, input_text, re.IGNORECASE))

                        for match in matches:
                            overlap = False
                            for existing_start, existing_end in highlight_spans:
                                if (
                                    match.start() < existing_end
                                    and match.end() > existing_start
                                ):
                                    overlap = True
                                    break

                            if not overlap:
                                highlight_spans.append((match.start(), match.end()))

                    highlight_spans.sort()

                    final_highlighted = ""
                    last_end = 0

                    for start, end in highlight_spans:
                        if start > last_end:
                            correct_text = input_text[last_end:start]
                            if correct_text:
                                final_highlighted += f'<span style="background-color:#d4edda; color:#155724; padding:2px 4px; border-radius:3px;">{correct_text}</span>'

                        claim_text = input_text[start:end]
                        final_highlighted += f'<span style="background-color:#ffcccc; color:#b71c1c; padding:2px 4px; border-radius:3px; font-weight:bold;">{claim_text}</span>'
                        last_end = end

                    if last_end < len(input_text):
                        correct_text = input_text[last_end:]
                        if correct_text:
                            final_highlighted += f'<span style="background-color:#d4edda; color:#155724; padding:2px 4px; border-radius:3px;">{correct_text}</span>'

                    if not highlight_spans:
                        final_highlighted = f'<span style="background-color:#d4edda; color:#155724; padding:2px 4px; border-radius:3px;">{input_text}</span>'

                    st.markdown(f"### {get_text('highlighted_content')}")
                    st.markdown(f"**{get_text('green_highlights')}**")
                    st.markdown(f"**{get_text('red_highlights')}**")
                    st.markdown("---")
                    st.markdown(final_highlighted, unsafe_allow_html=True)
                    st.markdown("---")

                    st.markdown(f"### {get_text('detected_claims')}")
                    for i, (claim, reason, source) in enumerate(claims, 1):
                        st.markdown(
                            f"""
                        <div class="claim-card" style="margin-bottom: 2.5rem;">
                            <h4 style='color:#3b4cca;'>CLAIM {i}</h4>
                            <p><strong>Incorrect Text:</strong> <code>{claim.strip()}</code></p>
                            <div style="background:#b71c1c; color:white; padding:0.75rem 1rem; border-radius:6px; margin:0.5rem 0 1rem 0; font-weight:600;">
                                WHY IT'S PROBLEMATIC:<br>
                                <span style='font-weight:400'>{reason.strip()}</span>
                            </div>
                            <div style="background:#fff; border-left:6px solid #28a745; padding:0.5rem 1rem; border-radius:6px; margin-bottom:0.5rem;">
                                <span style='color:#28a745; font-weight:600;'>RELIABLE SOURCE:</span><br>
                                <span style='color:#222'>{source.strip()}</span>
                            </div>
                        </div>
                        """,
                            unsafe_allow_html=True,
                        )

                    if generate_summary and "SUMMARY:" in result.upper():
                        summary_match = re.search(
                            r"SUMMARY:(.*?)(?=\n\n|\n- Incorrect Text:|$)",
                            result,
                            re.DOTALL | re.IGNORECASE,
                        )
                        if summary_match:
                            summary_text = summary_match.group(1).strip()
                            st.markdown("### 📋 Analysis Summary")
                            st.markdown(
                                f"""
                            <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 1.5rem; border-radius: 10px; margin: 1rem 0;">
                                <h4 style="color: white; margin-bottom: 1rem;">Overall Assessment</h4>
                                <p style="font-size: 1.1rem; line-height: 1.6;">{summary_text}</p>
                            </div>
                            """,
                                unsafe_allow_html=True,
                            )

            except Exception as e:
                st.error(f"Gemini API error: {e}")

if "misinfo_claims" in st.session_state and st.session_state["misinfo_claims"]:
    st.markdown(f"### {get_text('generate_poster')}")
    st.markdown(get_text("poster_description"))

    if st.button(get_text("generate_poster_button"), use_container_width=True):
        claims = st.session_state["misinfo_claims"]
        input_text = st.session_state["input_text"]

        try:
            with st.spinner("Generating poster image..."):
                poster_image = generate_poster_image(claims)

                img_byte_arr = io.BytesIO()
                poster_image.save(img_byte_arr, format="PNG")
                img_byte_arr.seek(0)

                st.markdown("### Generated Poster")
                st.image(
                    poster_image,
                    caption="Health Misinformation Alert Poster",
                    use_container_width=True,
                )

                st.download_button(
                    label="Download Poster (PNG)",
                    data=img_byte_arr.getvalue(),
                    file_name="health_misinformation_poster.png",
                    mime="image/png",
                )

                st.success(get_text("poster_generated"))

        except Exception as e:
            st.error(f"Poster generation failed: {e}")

if "selected_analysis" in st.session_state and st.session_state.selected_analysis:
    st.markdown("---")
    st.markdown("### 📋 Selected Analysis Details")

    analysis = st.session_state.selected_analysis
    timestamp = datetime.fromisoformat(analysis["timestamp"]).strftime(
        "%B %d, %Y at %I:%M %p"
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Input Length", f"{analysis.get('input_length', 0)} chars")
    with col2:
        st.metric("Claims Found", analysis.get("claims_count", 0))
    with col3:
        st.metric("Analysis Depth", analysis.get("analysis_depth", "Standard"))

    st.info(f"**Analysis performed on:** {timestamp}")
    st.info(
        f"**Confidence Threshold:** {analysis.get('confidence_threshold', 0.7):.1f}"
    )

    if st.button("Clear Selection", key="clear_selection"):
        del st.session_state.selected_analysis
        st.rerun()

st.markdown("---")
st.markdown(
    """
<div style="text-align: center; color: #666; padding: 2rem;">
    <p>Powered by Google Gemini AI | Reliable sources: WHO, CDC, NIH</p>
    <p>This tool helps identify potential health misinformation but should not replace professional medical advice.</p>
</div>
""",
    unsafe_allow_html=True,
)

st.sidebar.header(f"🔎 {get_text('fact_check_header')}")
fact_check_query = st.sidebar.text_input(
    get_text("fact_check_input"), placeholder=get_text("fact_check_placeholder")
)
if st.sidebar.button(get_text("search_button")):
    if not fact_check_query.strip():
        st.sidebar.warning(get_text("no_query_warning"))
    else:
        if not initialize_gemini():
            st.sidebar.error("API key not configured")
            st.stop()

        with st.sidebar:
            with st.spinner(get_text("finding_articles")):
                try:
                    source_detail = (
                        "Include detailed source information with titles and URLs."
                        if include_sources
                        else "Provide basic source information."
                    )

                    prompt = f"""
List several reputable articles from WHO, CDC, or NIH that are relevant to the following health claim.
{source_detail}
Do not provide a summary or verdict, just the list of articles.

Claim: {fact_check_query}
"""
                    response = model.generate_content(prompt)
                    result = response.text
                    st.sidebar.success(get_text("relevant_articles"))
                    st.sidebar.markdown(result)
                except Exception as e:
                    st.sidebar.error(f"Gemini API error: {e}")
