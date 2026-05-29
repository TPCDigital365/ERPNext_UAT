"""
AI Service Module - LLM Integration for ITSM

Handles classification, recommendations, and automation using AI.
"""

import frappe
from typing import Dict, List, Optional
from abc import ABC, abstractmethod


class LLMProvider(ABC):
    """Abstract base class for LLM providers"""
    
    @abstractmethod
    def classify_incident(self, title: str, description: str, context: str = "") -> Dict:
        """Classify incident and return category, priority, impact"""
        pass
    
    @abstractmethod
    def get_recommendations(self, category: str, description: str) -> Dict:
        """Get solution recommendations based on incident"""
        pass
    
    @abstractmethod
    def extract_root_cause(self, incident_description: str, resolution: str) -> str:
        """Extract root cause from incident and resolution"""
        pass


class OpenAIProvider(LLMProvider):
    """OpenAI GPT provider implementation"""
    
    def __init__(self):
        try:
            settings = frappe.get_cached_doc("AI Service Settings")
            self.api_key = settings.openai_api_key
            self.model = settings.openai_model or "gpt-4"
            self.base_url = settings.openai_base_url or "https://api.openai.com/v1"
        except:
            self.api_key = None
            self.model = "gpt-4"
            self.base_url = "https://api.openai.com/v1"
    
    def classify_incident(self, title: str, description: str, context: str = "") -> Dict:
        """Use OpenAI to classify incident"""
        try:
            import openai
            openai.api_key = self.api_key
            
            prompt = self._build_classification_prompt(title, description, context)
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an IT incident classification expert. Respond in JSON format."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.2,
                timeout=30
            )
            
            result_text = response.choices[0].message.content
            return frappe.safe_json_loads(result_text)
            
        except Exception as e:
            frappe.log_error(f"OpenAI Classification Error: {str(e)}", "AI Service")
            return {}
    
    def get_recommendations(self, category: str, description: str) -> Dict:
        """Get recommendations using OpenAI"""
        try:
            import openai
            openai.api_key = self.api_key
            
            # Get KB articles related to this category
            kb_context = self._get_kb_context(category)
            
            prompt = f"""
Based on the following incident and knowledge base:

Incident Category: {category}
Description: {description}

Knowledge Base:
{kb_context}

Please provide:
1. Possible root causes (top 3)
2. Recommended solution steps (in order)
3. Workaround if quick fix available
4. Time estimate to resolution

Respond in JSON format with keys: root_causes (list), solution (string), workaround (string), time_estimate (string)
            """
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "You are an IT support specialist providing solutions."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3,
                timeout=30
            )
            
            result_text = response.choices[0].message.content
            return frappe.safe_json_loads(result_text)
            
        except Exception as e:
            frappe.log_error(f"OpenAI Recommendation Error: {str(e)}", "AI Service")
            return {}
    
    def extract_root_cause(self, incident_description: str, resolution: str) -> str:
        """Extract root cause for knowledge base learning"""
        try:
            import openai
            openai.api_key = self.api_key
            
            prompt = f"""
Incident: {incident_description}
Resolution: {resolution}

Extract the root cause in 1-2 sentences.
            """
            
            response = openai.ChatCompletion.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.2,
                timeout=20
            )
            
            return response.choices[0].message.content
            
        except Exception as e:
            frappe.log_error(f"OpenAI Root Cause Extraction Error: {str(e)}", "AI Service")
            return ""
    
    def _build_classification_prompt(self, title: str, description: str, context: str) -> str:
        """Build prompt for incident classification"""
        return f"""
Classify the following IT incident:

Title: {title}
Description: {description}
Context: {context}

Assign:
1. category (Infrastructure, Application, Network, Database, Hardware, Software, Other)
2. priority (Critical, High, Medium, Low)
3. impact (Critical, High, Medium, Low)
4. confidence (0-100 scale)

Respond ONLY with valid JSON: {{"category": "...", "priority": "...", "impact": "...", "confidence": ...}}
        """
    
    def _get_kb_context(self, category: str) -> str:
        """Retrieve KB articles for context"""
        try:
            kb_articles = frappe.db.sql("""
                SELECT title, content
                FROM `tabKnowledge Base Article`
                WHERE category = %s AND status = 'Published'
                ORDER BY creation DESC
                LIMIT 3
            """, (category,), as_dict=True)
            
            context = ""
            for article in kb_articles:
                context += f"- {article.title}: {article.content[:200] if article.content else ''}...\n"
            
            return context or "No KB articles found for this category."
        except:
            return "No KB articles found for this category."


class IncidentClassifier:
    """High-level incident classifier interface"""
    
    def __init__(self):
        try:
            self.settings = frappe.get_cached_doc("AI Service Settings")
        except:
            self.settings = None
        self.provider = self._get_provider()
    
    def _get_provider(self) -> LLMProvider:
        """Get LLM provider instance"""
        if not self.settings:
            return OpenAIProvider()
        
        provider_type = self.settings.ai_provider or "openai"
        
        if provider_type == "openai":
            return OpenAIProvider()
        else:
            raise ValueError(f"Unknown AI provider: {provider_type}")
    
    def classify(self, description: str, title: str, history_context: str = "") -> Dict:
        """Classify incident"""
        return self.provider.classify_incident(title, description, history_context)
    
    def get_recommendations(self, category: str, description: str) -> Dict:
        """Get recommendations"""
        return self.provider.get_recommendations(category, description)
