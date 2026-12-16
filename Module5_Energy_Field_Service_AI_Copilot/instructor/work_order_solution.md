# Instructor solution — Step 7 (work orders)

Add to `app/models.py`:

```python
class WorkOrderRequest(BaseModel):
    trace_id: str
    site_id: str = Field(..., pattern=r"^SITE-\d+$")
    priority: Literal["low", "medium", "high"]


class WorkOrder(BaseModel):
    work_order_id: str
    trace_id: str
    site_id: str
    equipment: str
    priority: str
    status: Literal["open", "in_progress", "done"] = "open"
    checks: list[str]
    escalate_to_specialist: bool
```

Change `app/main.py`:

```python
from .models import DiagnoseRequest, DiagnoseResponse, Feedback, WorkOrder, WorkOrderRequest

DIAGNOSES: dict[str, tuple[DiagnoseRequest, DiagnoseResponse]] = {}
WORK_ORDERS: dict[str, WorkOrder] = {}

# inside post_diagnose, before returning:
#     resp = diagnose(req); DIAGNOSES[resp.trace_id] = (req, resp); return resp

@app.post("/work-orders", response_model=WorkOrder, status_code=201)
def create_work_order(body: WorkOrderRequest):
    if body.trace_id not in DIAGNOSES:
        raise HTTPException(404, "unknown trace_id — diagnose first")
    req, resp = DIAGNOSES[body.trace_id]
    wo = WorkOrder(work_order_id=f"WO-{len(WORK_ORDERS) + 1:05d}", trace_id=body.trace_id, site_id=body.site_id,
                   equipment=req.equipment, priority=body.priority, checks=resp.diagnosis.checks_to_perform,
                   escalate_to_specialist=resp.diagnosis.escalate_to_specialist)
    WORK_ORDERS[wo.work_order_id] = wo
    return wo
```

Note: `test_work_order_priority_validated` sends an invalid priority with an unknown trace — validation (422) runs before the handler, so the order of checks is correct.
