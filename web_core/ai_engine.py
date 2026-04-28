from google import genai
from google.genai import types
from groq import Groq
import json
import re

class AIEngine:
    def __init__(self, gemini_key, cohere_key, groq_key, xai_key=None):
        try:
            # Initialize with key, but handle the case where it might be empty
            self.gemini_client = genai.Client(api_key=gemini_key or "MISSING_KEY")
        except Exception as e:
            print(f"Warning: Gemini Client failed to initialize: {e}")
            self.gemini_client = None
            
        try:
            self.groq_client = Groq(api_key=groq_key or "MISSING_KEY")
        except Exception as e:
            print(f"Warning: Groq Client failed to initialize: {e}")
            self.groq_client = None

    def analyze_dataset(self, filename, columns, rows_sample, stats_summary):
        prompt = f"""
        ACTÚA COMO UN ANALISTA DE DATOS SENIOR Y ESTRATEGA INSTITUCIONAL DE CIUDAD DON BOSCO.
        CONTEXTO INSTITUCIONAL: Ciudad Don Bosco es una institución salesiana de innovación social en Colombia.
        ARCHIVO FUENTE: {filename}
        COLUMNAS REALES DEL DATASET: {columns}
        MUESTRA DE DATOS: {rows_sample}
        ESTADÍSTICAS Y FRECUENCIAS: {stats_summary}
        
        OBJETIVOS DEL ANALISIS:
        1. PATRONES: Correlaciones y distribuciones no evidentes.
        2. IMPACTO SOCIAL: Impacto en la población atendida.
        3. ANOMALÍAS: Valores atípicos.
        4. RECOMENDACIONES: 3 acciones estratégicas.
        5. GRÁFICA ÓPTIMA: Visualización clave.
        
        RESPONDE EXCLUSIVAMENTE EN JSON PLANO:
        {{
            "tema": "...",
            "estadisticas": ["...", "..."],
            "conclusion": "...",
            "grafica_sugerida": {{"tipo": "...", "eje_x": "...", "eje_y": "...", "label": "..."}}
        }}
        """
        if not self.gemini_client or not self.groq_client:
            return {"error": "API Keys no configuradas correctamente. Por favor verifica las variables de entorno."}, "Error de Configuración"

        try:
            response = self.gemini_client.models.generate_content(
                model='gemini-2.0-flash', contents=prompt,
                config=types.GenerateContentConfig(temperature=0.3)
            )
            return json.loads(self._clean_json(response.text)), "Gemini 2.0 Flash"
        except Exception as e:
            if "API_KEY_INVALID" in str(e) or "No API key" in str(e):
                return {"error": "La API KEY de Gemini no es válida o no fue proporcionada."}, "Error de Autenticación"
            
            try:
                res = self.groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": prompt}]
                )
                return json.loads(self._clean_json(res.choices[0].message.content)), "Groq Llama-3.3"
            except Exception as e2:
                return {"error": f"Error en todos los modelos: {str(e2)}"}, "Error Fatal"

    def chat_query(self, filename, columns, rows_sample, user_query, all_sheets=None, stats_summary=None, column_aliases=None):
        """Sinergia Colaborativa con Mapeo de Precisión y Auditoría de Datos."""
        
        # ── FASE 1: EL ANALISTA AUDITOR (Groq Llama-3.3) ──
        if not self.gemini_client or not self.groq_client:
            return "<b>Error de Configuración:</b> Las API Keys (Gemini/Groq) no están configuradas en el servidor. El sistema no puede procesar la consulta.", "Configuración Requerida"

        # ── FASE 1: EL ANALISTA AUDITOR (Groq Llama-3.3) ──
        # ... (rest of the prompt logic)
        analyst_prompt = f"""
        ERES UN ASISTENTE INTELIGENTE EXPERTO Y MULTIPROPÓSITO DE CIUDAD DON BOSCO.
        
        MISIÓN:
        1. Puedes responder CUALQUIER pregunta del usuario (generales, cultura, chistes, consejos, etc.).
        2. Si la pregunta se refiere a los datos del archivo '{filename}', usa el contexto técnico proporcionado abajo para dar una respuesta experta y auditar la calidad.
        
        CONTEXTO TÉCNICO (Solo usar si la pregunta es sobre los datos):
        - MAPEO DE CABECERAS (Letra -> Nombre Real): {column_aliases}
        - LLAVES DISPONIBLES: {columns}
        - RESUMEN GLOBAL ESTADÍSTICO: {stats_summary if stats_summary else "N/A"}
        - MUESTRA DE DATOS REALES: {rows_sample}
        
        CONSULTA DEL USUARIO: "{user_query}"
        
        REGLAS DE ORO:
        - Si la pregunta es sobre los datos y estos parecen desordenados o con errores en el Excel, inicia con una **[ADVERTENCIA DE DATOS]** en negrita.
        - Si la pregunta es general, responde de forma amable y profesional.
        - Usa HTML básico para dar formato (negritas, listas, etc.).
        - Mantén siempre una personalidad servicial y alineada con los valores de Ciudad Don Bosco.
        """
        
        try:
            analyst_res = self.groq_client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[{"role": "user", "content": analyst_prompt}],
                temperature=0.5
            )
            analytical_response = analyst_res.choices[0].message.content
            analyst_provider = "Analista Auditor (Groq Llama-3.3)"
        except Exception as e:
            analytical_response = f"Error en fase de análisis (¿API Key válida?): {str(e)}"
            analyst_provider = "Error"

        # ── FASE 2: EL PINTOR ESPECIALISTA EN VISUALIZACIÓN ──
        painter_prompt = f"""
        ACTÚA COMO EL PINTOR ESPECIALISTA.
        TU MISIÓN: Basado en el análisis: "{analytical_response}" y los datos {column_aliases}, diseña una gráfica.
        
        INSTRUCCIONES:
        1. Usa solo las LETRAS (A, B, C...) del mapeo como llaves.
        2. Si la columna solicitada NO EXISTE o ESTÁ VACÍA según el resumen estadístico, NO generes el bloque y en su lugar responde con una breve explicación técnica del por qué no se puede dibujar.
        3. Respuesta formato: [CHART_CONFIG: {{"tipo": "bar|line|pie|radar", "eje_x": "LETRA", "eje_y": "LETRA_O___count___", "label": "Título"}}]
        4. Si el análisis del paso anterior es una respuesta general (chiste, saludo, cultura, etc.) y NO requiere una visualización de datos del archivo, NO generes ningún bloque [CHART_CONFIG].
        """
        
        painter_config = ""
        painter_provider = ""
        
        try:
            painter_res = self.gemini_client.models.generate_content(
                model='gemini-2.0-flash',
                contents=painter_prompt,
                config=types.GenerateContentConfig(temperature=0.1)
            )
            res_text = painter_res.text
            if "[CHART_CONFIG:" in res_text:
                painter_config = res_text
                painter_provider = " & Pintor Especialista (Gemini 2.0)"
            else:
                painter_config = f"<div class='mt-3 p-3 border-start border-danger bg-danger bg-opacity-10 small'><i class='fas fa-exclamation-triangle me-2'></i><b>Nota del Pintor:</b> {res_text}</div>"
                painter_provider = " & Auditoría de Gráfico"
        except Exception as e:
            try:
                fallback_painter = self.groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": painter_prompt}]
                )
                res_text = fallback_painter.choices[0].message.content
                if "[CHART_CONFIG:" in res_text:
                    painter_config = res_text
                    painter_provider = " & Pintor de Respaldo (Groq)"
                else:
                    painter_config = f"<div class='mt-3 p-3 border-start border-danger bg-danger bg-opacity-10 small'><b>Nota del Pintor:</b> {res_text}</div>"
            except Exception as e2:
                painter_config = f"<div class='mt-3 p-3 border-start border-danger bg-danger bg-opacity-10 small'><b>Error de Visualización:</b> {str(e2)}</div>"

        final_response = f"{analytical_response}\n\n{painter_config}"
        return final_response, analyst_provider + (painter_provider if painter_provider else "")

    def _clean_json(self, text):
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match: return match.group(0)
        return text.strip('`\n ').removeprefix('json').strip()
