from fastapi import APIRouter, Request

from app.services.postman_service import generate_and_save_postman_collection


router = APIRouter(prefix="/docs", tags=["docs"])


@router.get("/postman")
def get_postman_collection(request: Request) -> dict:
    return generate_and_save_postman_collection(request.app)
