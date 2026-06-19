from google import genai
from google.genai import types
from groq import Groq
from openai import OpenAI
import json
import re

class AIEngine:
    def __init__(self, gemini_key, groq_key, openrouter_key=None, openai_key=None):
        try:
            self.gemini_client = genai.Client(api_key=gemini_key or "MISSING_KEY")
        except Exception as e:
            print(f"Warning: Gemini Client failed to initialize: {e}")
            self.gemini_client = None
            
        try:
            self.groq_client = Groq(api_key=groq_key or "MISSING_KEY")
        except Exception as e:
            print(f"Warning: Groq Client failed to initialize: {e}")
            self.groq_client = None

        try:
            self.openai_client = OpenAI(api_key=openai_key or "MISSING_KEY")
        except Exception:
            self.openai_client = None

        try:
            self.openrouter_client = OpenAI(
                base_url="https://openrouter.ai/api/v1",
                api_key=openrouter_key or "MISSING_KEY",
            )
        except Exception:
            self.openrouter_client = None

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

    def chat_query(self, filename, columns, rows_sample, user_query, active_sheet=None, all_sheets=None, all_sheets_summary=None, stats_summary=None, column_aliases=None):
        """Sinergia Colaborativa con Mapeo de Precisión y Auditoría de Datos."""
        
        # ── DICCIONARIO DE PROMPTS MAESTROS (CONTEXTO DE HOJA ACTIVA Y HOJAS DEL LIBRO) ──
        analyst_prompt = f"""
        ACTÚA COMO UN ANALISTA ESTRATÉGICO SENIOR DE CIUDAD DON BOSCO (CDB).
        
        SITUACIÓN ACTUAL:
        - Estás analizando el archivo: '{filename}'
        - ESTÁS UBICADO EN LA HOJA: '{active_sheet if active_sheet else "Hoja Principal"}'
        
        CONTEXTO DE LAS HOJAS DEL LIBRO:
        - HOJAS DISPONIBLES: {', '.join(all_sheets) if all_sheets else 'Sin datos de hojas'}
        - RESUMEN DE HOJAS:
{all_sheets_summary if all_sheets_summary else 'No hay resumen de hojas disponible.'}
        
        REGLA PRINCIPAL: Prioriza la hoja activa '{active_sheet}' para responder. Si la consulta necesita datos de otra hoja o menciona un nombre de hoja distinto, reconoce esa hoja y sugiere cambiar a ella o usar sus datos cuando sea relevante.
        Si la consulta menciona explícitamente la hoja activa '{active_sheet}' o una variante de su nombre, no digas que debes cambiar de hoja: responde usando exclusivamente la hoja activa.
        Si no tienes suficientes datos de la hoja activa para responder con precisión, explica claramente que la información no es suficiente y evita sugerir cambios innecesarios de hoja.
        
        CONTEXTO TÉCNICO DE LA HOJA '{active_sheet}':
        - COLUMNAS (Mapeo Letra -> Nombre Real): {column_aliases}
        - LISTADO COMPLETO DE LLAVES: {columns}
        - RESUMEN ESTADÍSTICO DE ESTA HOJA: {stats_summary if stats_summary else "No hay estadísticas disponibles para esta hoja."}
        - MUESTRA DE DATOS REALES: {rows_sample}
        
        INSTRUCCIONES DE FORMATO (ESTILO DASHBOARD):
        1. NO respondas con párrafos largos.
        2. Usa ESTRUCTURAS VISUALES: 
           - Emplea tablas de texto (separadas con | o ---).
           - Usa listas con iconos (•, ➔, 📊).
           - Usa "Bloques de Resumen" (ej: [ KPI: 85% ]).
        3. RESALTA los datos clave en negrita.
        4. Si los datos parecen inconsistentes, advierte con un **[ADVERTENCIA DE DATOS]**.
        
        CONSULTA DEL USUARIO: "{user_query}"
        """

        # ── FASE 1: EL ANALISTA AUDITOR (ORDEN ESPECIFICADO: GEMINI -> GROQ -> OPENROUTER -> OPENAI) ──
        import datetime
        def log_failure(provider, err):
            try:
                with open('ai_error_log.txt', 'a', encoding='utf-8') as f:
                    f.write(f"[{datetime.datetime.now()}] {provider} FAILED: {str(err)}\n")
            except Exception:
                pass

        try:
            # 1. Gemini
            analyst_res = self.gemini_client.models.generate_content(
                model='gemini-2.0-flash',
                contents=analyst_prompt,
                config=types.GenerateContentConfig(temperature=0.4)
            )
            analytical_response = analyst_res.text
            analyst_provider = "Analista Auditor (Gemini 2.0)"
        except Exception as e:
            log_failure("Gemini", e)
            try:
                # 2. Groq
                analyst_res = self.groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": analyst_prompt}],
                    temperature=0.4
                )
                analytical_response = analyst_res.choices[0].message.content
                analyst_provider = "Analista Auditor (Groq Llama-3.3)"
            except Exception as e:
                log_failure("Groq", e)
                try:
                    # 3. OpenRouter (PAGO - Último recurso 1)
                    res = self.openrouter_client.chat.completions.create(
                        model="google/gemini-2.0-flash-001",
                        messages=[{"role": "user", "content": analyst_prompt}],
                        temperature=0.4
                    )
                    analytical_response = res.choices[0].message.content
                    analyst_provider = "Analista Auditor (OpenRouter)"
                except Exception as e:
                    log_failure("OpenRouter", e)
                    try:
                        # 4. OpenAI (PAGO - Último recurso 2)
                        res = self.openai_client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[{"role": "user", "content": analyst_prompt}],
                            temperature=0.4
                        )
                        analytical_response = res.choices[0].message.content
                        analyst_provider = "Analista Auditor (OpenAI GPT-4o)"
                    except Exception as e_final:
                        log_failure("OpenAI", e_final)
                        error_msg = f"Gemini: falló. Groq: falló. OpenAI: {str(e_final)}"
                        analytical_response = f"<b>[ERROR CRÍTICO]</b> No se pudo conectar con ningún cerebro. Verifica tus llaves de API.<br><br><small><i>Detalle Técnico: {error_msg}</i></small>"
                        analyst_provider = "Fallo General"

        # ── FASE 2: EL PINTOR ESPECIALISTA (ESTABILIZADO) ──
        painter_prompt = f"""
        ACTÚA COMO EL ESPECIALISTA EN VISUALIZACIÓN DE LUMINA.
        Tu misión es generar el bloque de configuración para ilustrar el análisis.

        OPCIONES:
        1. DATOS DIRECTOS (ALTA PRIORIDAD): Si el análisis ya tiene números (ej: 10 hombres, 20 mujeres), úsalos:
           <<<CHART_CONFIG: {{"tipo": "bar", "labels": ["Hombres", "Mujeres"], "data": [10, 20], "label": "Distribución"}}>>>

        2. MODO DINÁMICO: Si el análisis habla de una columna pero no da números, usa la letra:
           <<<CHART_CONFIG: {{"tipo": "bar", "eje_x": "LETRA", "eje_y": "__count__", "label": "Título"}}>>>

        3. GRÁFICA DE PASTEL (CIRCULAR): Si el usuario pide explícitamente gráfica circular o de pastel, o si los datos representan partes de un todo (100%), usa "tipo": "pie":
           <<<CHART_CONFIG: {{"tipo": "pie", "eje_x": "LETRA", "eje_y": "__count__", "label": "Título"}}>>>

        REGLA: Siempre intenta graficar algo útil. Si el usuario pide una gráfica de X, y el análisis menciona X, genera el bloque. Responde ÚNICA Y EXCLUSIVAMENTE con el bloque <<<CHART_CONFIG: {{...}}>>>. NO agregues ningún otro texto, ni saludos, ni explicaciones.
        CRÍTICO: El JSON dentro de <<<CHART_CONFIG: ...>>> debe ser texto plano. NO uses bloques de código markdown (```json).
        Columnas: {column_aliases}
        Petición: "{user_query}"
        """
        
        painter_config = ""
        painter_provider = ""
        
        try:
            # 1. Gemini
            painter_res = self.gemini_client.models.generate_content(
                model='gemini-2.0-flash',
                contents=painter_prompt,
                config=types.GenerateContentConfig(temperature=0.1)
            )
            res_text = painter_res.text.strip()
            if "<<<CHART_CONFIG:" in res_text:
                painter_config = res_text
                painter_provider = " & Pintor Especialista (Gemini 2.0)"
            else:
                painter_config = "" # Silencio absoluto si no hay gráfica
                painter_provider = ""
        except Exception:
            try:
                # 2. Groq
                fallback_painter = self.groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=[{"role": "user", "content": painter_prompt}],
                    temperature=0.1
                )
                res_text = fallback_painter.choices[0].message.content.strip()
                if "<<<CHART_CONFIG:" in res_text:
                    painter_config = res_text
                    painter_provider = " & Pintor de Respaldo (Groq)"
                else:
                    painter_config = ""
            except Exception:
                try:
                    # 3. OpenRouter
                    fallback_painter = self.openrouter_client.chat.completions.create(
                        model="google/gemini-2.0-flash-001",
                        messages=[{"role": "user", "content": painter_prompt}],
                        temperature=0.1
                    )
                    res_text = fallback_painter.choices[0].message.content.strip()
                    if "<<<CHART_CONFIG:" in res_text:
                        painter_config = res_text
                        painter_provider = " & Pintor de Respaldo (OpenRouter)"
                    else:
                        painter_config = ""
                except Exception:
                    try:
                        # 4. OpenAI
                        fallback_painter = self.openai_client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[{"role": "user", "content": painter_prompt}],
                            temperature=0.1
                        )
                        res_text = fallback_painter.choices[0].message.content.strip()
                        if "<<<CHART_CONFIG:" in res_text:
                            painter_config = res_text
                            painter_provider = " & Pintor de Respaldo (OpenAI)"
                        else:
                            painter_config = ""
                    except Exception:
                        painter_config = ""

        final_response = f"{analytical_response}\n\n{painter_config}"
        return final_response, analyst_provider + (painter_provider if painter_provider else "")

    def _clean_json(self, text):
        match = re.search(r'\{.*\}', text, re.DOTALL)
        if match: return match.group(0)
        return text.strip('`\n ').removeprefix('json').strip()
