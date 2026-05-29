import frappe
from abc import ABC, abstractmethod
from typing import Dict


class LLMProvider(ABC):
    @abstractmethod
    def classify_incident(self, title: str, description: str, context: str = "") -> Dict:
        pass

    @abstractmethod
    def get_recommendations(self, category: str, description: str) -> Dict:
        pass


class OpenAIProvider(LLMProvider):
    def __init__(self):
        try:
            settings = frappe.get_cached_doc("AI Service Settings")
            self.api_key = settings.openai_api_key
            self.model = settings.openai_model or "gpt-4"
            self.base_url = settings.openai_base_url or "https://api.openai.com/v1"
        except Exception:
            self.api_key = None
            self.model = "gpt-4"
            self.base_url = "https://api.openai.com/v1"

    def _client(self):
        from openai import OpenAI
        return OpenAI(api_key=self.api_key, base_url=self.base_url)

    def classify_incident(self, title: str, description: str, context: str = "") -> Dict:
        try:
            prompt = f"""Classify the following IT incident:

Title: {title}
Description: {description}
Context: {context}

Assign category (Infrastructure/Application/Network/Database/Hardware/Software/Other),
priority (Critical/High/Medium/Low), impact (Critical/High/Medium/Low),
and confidence (0-100).

Respond ONLY with valid JSON: {{"category":"...","priority":"...","impact":"...","confidence":...}}"""

            response = self._client().chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an IT incident classification expert. Respond in JSON only."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.2,
                timeout=30,
            )
            return frappe.parse_json(response.choices[0].message.content)
        except Exception as e:
            frappe.log_error(f"OpenAI Classification Error: {e}", "AI Service")
            return {}

    def get_recommendations(self, category: str, description: str) -> Dict:
        try:
            kb_context = self._get_kb_context(category)
            prompt = f"""Based on this incident, provide recommendations:

Category: {category}
Description: {description}

Knowledge Base:
{kb_context}

Respond in JSON: {{"suggestions":"...","solution":"...","workaround":"...","time_estimate":"..."}}"""

            response = self._client().chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an IT support specialist."},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.3,
                timeout=30,
            )
            return frappe.parse_json(response.choices[0].message.content)
        except Exception as e:
            frappe.log_error(f"OpenAI Recommendation Error: {e}", "AI Service")
            return {}

    def _get_kb_context(self, category: str) -> str:
        try:
            articles = frappe.db.sql(
                """SELECT title, content FROM `tabKnowledge Base Article`
                   WHERE category = %s AND status = 'Published'
                   ORDER BY creation DESC LIMIT 3""",
                (category,),
                as_dict=True,
            )
            if not articles:
                return "No KB articles found."
            return "\n".join(f"- {a.title}: {(a.content or '')[:200]}..." for a in articles)
        except Exception:
            return "No KB articles found."


class IncidentClassifier:
    def __init__(self):
        try:
            self.settings = frappe.get_cached_doc("AI Service Settings")
        except Exception:
            self.settings = None
        self.provider = self._get_provider()

    def _get_provider(self) -> LLMProvider:
        provider_type = (self.settings.ai_provider if self.settings else None) or "openai"
        if provider_type == "openai":
            return OpenAIProvider()
        raise ValueError(f"Unknown AI provider: {provider_type}")

    def classify(self, title: str, description: str, history_context: str = "") -> Dict:
        return self.provider.classify_incident(title, description, history_context)

    def get_recommendations(self, category: str, description: str) -> Dict:
        return self.provider.get_recommendations(category, description)
