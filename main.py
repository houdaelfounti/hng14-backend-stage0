from fastapi import FastAPI, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
import requests
from datetime import datetime

app = FastAPI()

# Requirement: CORS header Access-Control-Allow-Origin: *
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/classify")
async def classify_name(name: str = Query(None)):
    # 1. Input Validation
    # Missing or empty name
    if name is None or name.strip() == "":
        return Response(
            content='{"status": "error", "message": "Missing or empty name"}',
            status_code=status.HTTP_400_BAD_REQUEST,
            media_type="application/json"
        )
    
    # Non-string check (In FastAPI, if it's not a string, it usually triggers 422 automatically,
    # but we can add logic if name contains digits to be safe)
    if any(char.isdigit() for char in name):
        return Response(
            content='{"status": "error", "message": "Non-string name provided"}',
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            media_type="application/json"
        )

    try:
        # 2. External API Call
        external_api_url = f"https://api.genderize.io?name={name}"
        response = requests.get(external_api_url, timeout=5)
        
        if response.status_code != 200:
            return Response(
                content='{"status": "error", "message": "External API error"}',
                status_code=status.HTTP_502_BAD_GATEWAY,
                media_type="application/json"
            )
        
        raw_data = response.json()

        # 3. Genderize Edge Cases
        gender = raw_data.get("gender")
        count = raw_data.get("count", 0)

        if gender is None or count == 0:
            return {
                "status": "error", 
                "message": "No prediction available for the provided name"
            }

        # 4. Data Processing & Logic
        # Extract and rename count to sample_size
        probability = raw_data.get("probability", 0.0)
        sample_size = count
        
        # Compute is_confident
        is_confident = (probability >= 0.7) and (sample_size >= 100)
        
        # Generate ISO 8601 UTC timestamp
        processed_at = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")

        # 5. Success Response
        return {
            "status": "success",
            "data": {
                "name": name,
                "gender": gender,
                "probability": probability,
                "sample_size": sample_size,
                "is_confident": is_confident,
                "processed_at": processed_at
            }
        }

    except Exception:
        return Response(
            content='{"status": "error", "message": "Internal server error"}',
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            media_type="application/json"
        )