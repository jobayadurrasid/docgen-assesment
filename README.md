# Application Document Generator

A Python-based backend service that automates applicant document generation using Word templates, validates applicant information, and maintains document records in SQLite.

Built with **FastAPI**, **Pydantic**, **docxtpl**, and **SQLite**, the service generates professional application documents in Word and PDF formats while ensuring data consistency, backward compatibility, and reliable document storage.

## Features

- **Automated Document Generation:** Generate `.docx` documents dynamically using predefined Word templates.
- **PDF Generation:** Optionally convert generated Word documents into PDF format using the `include_pdf` parameter.
- **Template Customization:** Support optional reference numbers and configurable currencies.
- **Input Validation:** Validate applicant information, application dates, and payment amounts before processing.
- **Accurate Currency Formatting:** Preserve decimal precision and display formatted monetary values.
- **SQLite Persistence:** Store generated document information and maintain historical records.
- **Database Migration:** Automatically upgrade legacy database schemas without losing existing records.
- **Monthly Reports:** Generate monthly document statistics and financial summaries using SQL aggregation.
- **Document Download:** Download previously generated Word documents through the API.
- **Unique File Naming:** Prevent document overwrites, including when applicants have identical or non-ASCII names.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend development |
| FastAPI | REST API framework |
| Pydantic | Request validation and data modeling |
| docxtpl | Dynamic Word document generation |
| SQLite | Persistent document storage |
| SQL | Database queries and monthly aggregation |
| Pytest | Automated testing |
| Uvicorn | ASGI application server |

## Project Structure

```text
application-document-generator/
│
├── app/
│   ├── main.py                 # FastAPI application and endpoints
│   ├── models.py               # Pydantic request models
│   ├── services.py             # Document generation and PDF services
│   ├── utils.py                # Formatting and helper functions
│   └── db.py                   # SQLite database operations
│
├── templates/
│   └── application_template.docx
│
├── sample_data/
│   ├── request_new_fields.json
│   ├── request_invalid.json
│   └── legacy_documents.db
│
├── tests/                      # Automated tests
│
├── NOTES.md                    # Code investigation and request flow
├── CHANGES.md                  # Bug fixes and implementation details
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone <your-repository-url>
cd application-document-generator
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**Windows**

```bash
.venv\Scripts\activate
```

**Linux / macOS**

```bash
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the application

```bash
uvicorn app.main:app --reload
```

The API will be available at:

- **API:** http://127.0.0.1:8000
- **Swagger documentation:** http://127.0.0.1:8000/docs
- **ReDoc:** http://127.0.0.1:8000/redoc

## API Endpoints

| Method | Endpoint | Description |
|---|---|---|
| POST | `/generate` | Generate a Word document and optionally a PDF |
| GET | `/documents` | Retrieve generated document records |
| GET | `/documents/{id}/download` | Download a generated Word document |
| GET | `/reports/monthly?year=2026` | Retrieve monthly document and financial statistics |

## Generate Documents

**Endpoint**

```http
POST /generate
```

Generates an application document in Word format and optionally converts it into PDF.

### Request Parameters

| Parameter | Type | Required | Default | Description |
|---|---|---|---|---|
| `applicant_name` | string | Yes | — | Applicant's full name |
| `address` | string | No | — | Applicant's address |
| `application_date` | string | Yes | — | Application date in `YYYY-MM-DD` format |
| `reference_number` | string | No | — | Optional application reference number |
| `currency` | string | No | `BDT` | Currency code used for monetary values |
| `include_pdf` | boolean | No | `true` | Whether to generate a PDF version |
| `items` | array | Yes | — | List of application fees and amounts |

### Example Request

```json
{
  "applicant_name": "John Doe",
  "address": "Dhaka, Bangladesh",
  "application_date": "2026-11-15",
  "reference_number": "APP-2026-001",
  "currency": "BDT",
  "include_pdf": true,
  "items": [
    {
      "description": "Application Fee",
      "amount": 1500.00
    },
    {
      "description": "Processing Fee",
      "amount": 500.50
    }
  ]
}
```

### PDF Generation Behavior

The `include_pdf` parameter controls whether the service generates a PDF alongside the Word document.

| Value | Behavior |
|---|---|
| `true` | Generates both `.docx` and `.pdf` |
| `false` | Generates only `.docx` |

The service validates the request, calculates the total amount, renders the Word template, optionally converts the generated document into PDF, and stores the document information in SQLite.

## Monthly Report

**Endpoint**

```http
GET /reports/monthly?year=2026
```

Returns monthly statistics for the requested year.

The report includes:

- **Month:** Reporting month in `YYYY-MM` format.
- **Document Count:** Number of documents generated during the month.
- **Total Amount:** Combined amount of generated documents.

Monthly grouping and financial aggregation are performed directly in SQL rather than loading all records into application memory.

## Download a Document

**Endpoint**

```http
GET /documents/{id}/download
```

Returns the generated `.docx` file associated with the specified document ID.

If the requested document record does not exist or its associated file is missing, the API returns HTTP `404 Not Found`.

## Input Validation

The service validates incoming requests to prevent invalid data from reaching the document generation process.

Validation includes:

- Applicant information must satisfy the request model.
- The `items` list cannot be empty.
- Every item amount must be greater than zero.
- Application dates must be valid dates in `YYYY-MM-DD` format.
- Future application dates are rejected.
- Invalid requests return HTTP `422 Unprocessable Entity` with a descriptive validation message.

## Database Migration

The application supports automatic migration of the legacy SQLite database schema.

When the application starts:

1. The existing database schema is inspected.
2. Missing columns are added through migration logic.
3. Existing document records are preserved.
4. Historical application dates are populated using the date portion of `created_at`.

This allows the service to work with an existing production database without requiring historical records to be deleted or recreated.

## Running Tests

Run the automated test suite:

```bash
pytest
```

The tests cover application functionality, including:

- Request validation
- Monetary calculations and formatting
- Document generation
- Optional applicant information
- Currency formatting
- PDF generation behavior
- File naming and document isolation
- Database operations
- Legacy database compatibility
- Monthly reporting
- Document download

## Engineering Considerations

The implementation focuses on maintaining reliability in an existing production service.

Key considerations include:

- **Backward Compatibility:** New request fields remain optional where required, preserving compatibility with existing clients.
- **Data Integrity:** Existing database records are preserved during schema upgrades.
- **Input Safety:** Invalid requests are rejected before document generation.
- **File Isolation:** Generated documents use unique filenames to prevent accidental overwrites.
- **Financial Accuracy:** Monetary values retain their decimal precision.
- **Database Efficiency:** Monthly statistics are calculated using SQL aggregation.
- **Maintainability:** Request models, business logic, utility functions, and database operations are separated into dedicated modules.
- **Optional PDF Conversion:** PDF generation can be enabled or disabled without changing the existing Word document generation workflow.

## Project Documentation

Additional implementation details are available in:

- **[NOTES.md](NOTES.md):** Application request flow, architecture observations, and potential design risks.
- **[CHANGES.md](CHANGES.md):** Bug investigation, root causes, fixes, and implementation details.

## License

This project was developed as part of a Python Backend & AI Document Automation Developer technical assessment.
