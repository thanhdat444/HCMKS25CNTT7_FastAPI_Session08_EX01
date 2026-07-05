from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

app = FastAPI()

carriers = [
    {"id": 1, "code": "GHN", "name": "Giao Hang Nhanh", "max_weight_capacity": 5000, "status": "ACTIVE"},
    {"id": 2, "code": "GHTK", "name": "Giao Hang Tiet Kiem", "max_weight_capacity": 3000, "status": "ACTIVE"},
    {"id": 3, "code": "VTP", "name": "Viettel Post", "max_weight_capacity": 10000, "status": "SUSPENDED"}
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING"
    }
]

class CarrierRequestDTO(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str

class CarrierReponseDTO(BaseModel):
    code: str
    name: str = Field(..., min_length=3)
    max_weight_capacity: int = Field(..., gt=0)
    status: str

class ShipmentRequestDTO(BaseModel):
    carrier_id: int
    order_reference: str
    total_weight: int = Field(..., gt=0)
    dispatch_date: str
    shift: str

@app.post("/carriers", tags=["Carrier"])
def create_get_carrier(carrier: CarrierRequestDTO):
    for carrier_item in carriers:
        if (carrier_item.get("code") == carrier.code):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Duplicate code"
            )
    
    if (carrier.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid status"
        )
    
    new_carrier = {
        "id": max((c["id"] for c in carriers), default=0) + 1,
        "code": carrier.code,
        "name": carrier.name,
        "max_weight_capacity": carrier.max_weight_capacity,
        "status": carrier.status
    }
    
    carriers.append(new_carrier)

    return {
        "message": "Đã thêm nhà cung cấp dịch vụ thành công.",
        "data": new_carrier
    }

@app.get("/carriers", tags=["Carrier"])
def get_carriers(
    keyword: str | None = None,
    status_filter: str | None = None,
    min_weight: int | None = None
):
    if not carriers:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No list of partners"
        )
    
    result = []

    for carrier_item in carriers:
        if (keyword):
            if (
                keyword.lower() not in carrier_item["code"].lower()
                and keyword.lower() not in carrier_item["name"].lower()
            ):
                continue

        if (status_filter):
            if (carrier_item["status"] != status_filter):
                continue

        if (min_weight):
            if (carrier_item["max_weight_capacity"] < min_weight):
                continue

        result.append(carrier_item)
    
    return result

@app.get("/carriers/{carrier_id}", tags=["Carrier"])
def get_carriers_detail(carrier_id: int):
    for carrier_item in carriers:
        if (carrier_item.get("id") == carrier_id):
            return carrier_item
        
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found"
    )
    
@app.put("/carriers/{carrier_id}", tags=["Carrier"])
def update_carrier(carrier_id: int, carrier: CarrierReponseDTO):
    for index, carrier_item in enumerate(carriers):
        if (carrier_item["id"] == carrier_id):
            for other_carrier in carriers:
                if (
                    carrier.code == other_carrier["code"]
                    and other_carrier["id"] != carrier_id
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Duplicate code"
                    )
            
            if (carrier.status not in ["ACTIVE", "INACTIVE", "SUSPENDED"]):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid status"
                )
            
            update_data = carrier.model_dump()

            carriers[index].update(update_data)

            return {
                "message": "Update successful",
                "data": carriers[index]
            }
        
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found"
    )

@app.delete("/carriers/{carrier_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Carrier"])
def detele_carrier(carrier_id: int):
    for index,carrier_item in enumerate(carriers):
        if (carrier_item["id"] == carrier_id):
            carriers.pop(index)

            return {
                "message": "Delete successful"
            }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found"
    )

@app.post("/shipments")
def create_shipment(shipment: ShipmentRequestDTO):
    for carrier_item in carriers:
        if (carrier_item["id"] == shipment.carrier_id):

            if (carrier_item["status"] != "ACTIVE"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Carrier is not active"
                )
            
            if (shipment.total_weight  > carrier_item["max_weight_capacity"]):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Exceeds maximum weight capacity"
                )
            
            if shipment.shift not in ["MORNING", "AFTERNOON", "NIGHT"]:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid shift"
                )
            
            for shipment_item in shipments:
                if (
                    carrier_item["id"] == shipment.carrier_id
                    and shipment_item["dispatch_date"] == shipment.dispatch_date
                    and shipment_item["shift"] == shipment.shift
                ):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="Carrier already has a shipment in this shift"
                    )
                
            new_shipment = {
                "id": max((s["id"] for s in shipments), default=0) + 1,
                "carrier_id": shipment.carrier_id,
                "order_reference": shipment.order_reference,
                "total_weight": shipment.total_weight,
                "dispatch_date": shipment.dispatch_date,
                "shift": shipment.shift
            }

            shipments.append(new_shipment)

            return {
                "message": "Shipment created successfully",
                "data": new_shipment
            }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Carrier not found"
    )

@app.get("/shipments", tags=["Shipment"])
def get_shipment():
    if (not shipments):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shipment not found."
        )
    
    return shipments