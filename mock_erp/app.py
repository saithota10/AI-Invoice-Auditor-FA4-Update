
from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pathlib import Path
import json
import logging

logger = logging.getLogger("MockERP")

app = FastAPI(
    title="Mock ERP System",
    description="Mock ERP API for AI Invoice Auditor",
    version="1.0.0",
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "ERP_mockdata"

vendors_data = []
po_records_data = []
sku_master_data = []


def load_erp_data():
    """Load ERP data from JSON files"""
    global vendors_data, po_records_data, sku_master_data

    try:
        with open(DATA_DIR / "vendors.json", "r", encoding="utf-8") as f:
            vendors_data = json.load(f)
        logger.info("Loaded %s vendors", len(vendors_data))

        with open(DATA_DIR / "PO Records.json", "r", encoding="utf-8") as f:
            po_records_data = json.load(f)
        logger.info("Loaded %s PO records", len(po_records_data))

        with open(DATA_DIR / "sku_master.json", "r", encoding="utf-8") as f:
            sku_master_data = json.load(f)
        logger.info("Loaded %s SKU records", len(sku_master_data))

    except Exception as e:
        logger.exception("Error loading ERP data")
        raise


@app.on_event("startup")
async def startup_event():
    """Load ERP data when the server starts"""
    load_erp_data()
    logger.info("Mock ERP System ready")


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "vendors_loaded": len(vendors_data),
        "po_records_loaded": len(po_records_data),
        "sku_records_loaded": len(sku_master_data),
    }


@app.get("/vendor/{vendor_id}")
async def get_vendor(vendor_id: str):
    """
    Get vendor information by vendor ID

    Args:
        vendor_id: Vendor identifier (e.g., VEND-001)

    Returns:
        Vendor details including name, country, and default currency
    """
    vendor = next((v for v in vendors_data if v["vendor_id"] == vendor_id), None)

    if not vendor:
        raise HTTPException(
            status_code=404, detail=f"Vendor '{vendor_id}' not found in ERP system"
        )

    return {"success": True, "data": vendor}


@app.get("/po/{po_number}")
async def get_po(po_number: str):
    """
    Get Purchase Order details by PO number

    Args:
        po_number: Purchase Order number (e.g., PO-1001)

    Returns:
        PO details including vendor, line items, quantities, and prices
    """
    po = next((p for p in po_records_data if p["po_number"] == po_number), None)

    if not po:
        raise HTTPException(
            status_code=404,
            detail=f"Purchase Order '{po_number}' not found in ERP system",
        )

    return {"success": True, "data": po}


@app.get("/sku/{item_code}")
async def get_sku(item_code: str):
    """
    Get SKU/Item master data by item code

    Args:
        item_code: Item/SKU code (e.g., SKU-001)

    Returns:
        SKU details including category, unit of measure, and GST rate
    """
    sku = next((s for s in sku_master_data if s["item_code"] == item_code), None)

    if not sku:
        raise HTTPException(
            status_code=404, detail=f"SKU '{item_code}' not found in SKU master"
        )

    return {"success": True, "data": sku}


@app.exception_handler(404)
async def not_found_handler(request, exc):
    return JSONResponse(
        status_code=404,
        content={
            "success": False,
            "error": "Resource not found",
            "detail": str(exc.detail) if hasattr(exc, "detail") else "Not found",
        },
    )


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": "Internal server error",
            "detail": str(exc),
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
