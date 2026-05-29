# ERPNext Custom App

Custom Frappe application extending ERPNext with:
- Multi-company support (Line of Business + Company Code pattern)
- BIPO HR integration for employee syncing
- ITSM module (Incident, Service Request, Change Request)
- AI-powered incident classification and recommendations

## Directory Structure

```
erpnext_custom/
├── __init__.py              # Package initialization
├── __init_version__.py      # Version info
├── hooks.py                 # Frappe hooks (events, schedulers, fixtures)
├── install.py               # Installation and migration hooks
├── bipo_integration.py      # BIPO HR API connector and sync logic
├── itsm/
│   ├── __init__.py
│   ├── incident.py          # Incident doctype and AI processing
│   └── api.py              # REST API endpoints for ITSM
├── ai/
│   ├── __init__.py
│   └── classifier.py        # LLM provider abstraction (OpenAI, Claude, Ollama)
├── doctype_incident.json                 # Incident doctype definition
├── doctype_service_request.json           # Service Request doctype definition
├── doctype_bipo_settings.json            # BIPO configuration doctype
└── doctype_ai_service_settings.json      # AI configuration doctype
```

## Features

### 1. BIPO HR Integration
- OAuth2 authentication with BIPO Cloud
- Scheduled sync of employee data (daily configurable)
- Mapping of BIPO fields to ERPNext Employee doctype
- Sync logging and error handling
- Support for employee status tracking (Active/Inactive)

**Configuration:**
- Create BIPO Settings document with:
  - BIPO Base URL (https://ap9.bipocloud.com)
  - Client ID and Client Secret
  - Tenant ID
  - Enable auto-sync checkbox

### 2. ITSM Module

#### Doctypes:
- **Incident**: IT incident tracking with AI classification
  - Status: New → Assigned → In Progress → Resolved → Closed
  - Priority: Critical, High, Medium, Low
  - Impact: Critical, High, Medium, Low
  - AI-powered category, priority, and impact classification
  - AI suggestions and recommended solutions
  
- **Service Request**: User service requests
- **Change Request**: Change management
- **Service Catalog**: Available services

#### AI Features:
- **Auto-classification**: Incident → Category, Priority, Impact using LLM
- **Solution Recommendations**: Based on KB articles and incident history
- **Root Cause Analysis**: AI-powered root cause extraction
- **Confidence Scoring**: How confident the AI is in its classification

### 3. AI Service Integration
Support for multiple LLM providers:
- **OpenAI**: GPT-4 (recommended)
- **Claude**: Anthropic Claude API
- **Ollama**: Local open-source models

**Configuration:**
- Create AI Service Settings document with:
  - AI Provider selection (openai, claude, local_ollama)
  - API keys and endpoints
  - Enable/disable classification and recommendations

### 4. REST API
Endpoints for integration:
- `POST /api/method/erpnext_custom.itsm.api.create_incident`
- `POST /api/method/erpnext_custom.itsm.api.create_service_request`
- `GET /api/method/erpnext_custom.itsm.api.get_incident_suggestions`

## Installation

1. Copy `erpnext_custom` to `apps/` in frappe-bench
2. Run migrations: `bench migrate`
3. Create BIPO Settings document
4. Create AI Service Settings document
5. Enable scheduled jobs for employee sync

## Scheduled Jobs
- Daily: BIPO employee sync (configurable frequency)
- All: AI background processing for pending classifications

## Dependencies
- frappe
- erpnext
- requests (for BIPO API)
- openai (if using OpenAI provider)
- anthropic (if using Claude provider)

## Usage Examples

### Create Incident via API
```bash
curl -X POST http://localhost:8080/api/method/erpnext_custom.itsm.api.create_incident \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Email server down",
    "description": "Unable to send/receive emails",
    "category": "Infrastructure",
    "priority": "Critical"
  }'
```

### Get Incident Suggestions
```bash
curl -X GET "http://localhost:8080/api/method/erpnext_custom.itsm.api.get_incident_suggestions?incident_id=INC-001"
```

## Multi-Company Setup
To configure for multiple companies:
1. Create company records with LOB + Company Code naming pattern
2. Setup chart of accounts per company
3. Configure multi-currency if needed
4. Setup company-specific incident categories and workflows

## Future Enhancements
- [ ] Change Request workflow and approval engine
- [ ] Labor Supply module with rate cards
- [ ] Bank interface for accounting integration
- [ ] Advanced analytics and reporting
- [ ] Machine learning model fine-tuning
- [ ] Knowledge base learning from resolved incidents
