from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import List
import psycopg2
import os

DB_HOST = os.getenv("DB_HOST", "db")
DB_NAME = os.getenv("DB_NAME", "appdb")
DB_USER = os.getenv("DB_USER", "user")
DB_PASS = os.getenv("DB_PASS", "password")

app = FastAPI(title="ArgMax Mini - Dataset API")

class DatasetCreate(BaseModel):
    name: str
    description: str = None
    user_id: int

class DatasetUpdate(BaseModel):
    name: str = None
    description: str = None

def get_conn():
    return psycopg2.connect(
        host=DB_HOST,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASS
    )

# 마이그레이션 자동 수행
def init_db():
    conn = get_conn()
    cur = conn.cursor()
    with open("app/models.sql", "r") as f:
        cur.execute(f.read())
    conn.commit()
    cur.close()
    conn.close()

init_db()

@app.post("/datasets/", response_model=dict)
def create_dataset(dataset: DatasetCreate):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO datasets (name, description, user_id) VALUES (%s,%s,%s) RETURNING id",
        (dataset.name, dataset.description, dataset.user_id)
    )
    dataset_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()
    return {"id": dataset_id, "message": "Dataset created"}

@app.get("/datasets/", response_model=List[dict])
def list_datasets():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, name, description, user_id, created_at FROM datasets")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "name": r[1], "description": r[2], "user_id": r[3], "created_at": r[4]} for r in rows]

@app.get("/datasets/{dataset_id}", response_model=dict)
def get_dataset(dataset_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, name, description, user_id, created_at FROM datasets WHERE id=%s", (dataset_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"id": row[0], "name": row[1], "description": row[2], "user_id": row[3], "created_at": row[4]}

@app.put("/datasets/{dataset_id}", response_model=dict)
def update_dataset(dataset_id: int, dataset: DatasetUpdate):
    conn = get_conn()
    cur = conn.cursor()
    updates = []
    values = []
    if dataset.name:
        updates.append("name=%s")
        values.append(dataset.name)
    if dataset.description:
        updates.append("description=%s")
        values.append(dataset.description)
    values.append(dataset_id)
    cur.execute(f"UPDATE datasets SET {', '.join(updates)}, updated_at=NOW() WHERE id=%s RETURNING id", values)
    updated = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not updated:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"id": updated[0], "message": "Dataset updated"}

@app.delete("/datasets/{dataset_id}", response_model=dict)
def delete_dataset(dataset_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM datasets WHERE id=%s RETURNING id", (dataset_id,))
    deleted = cur.fetchone()
    conn.commit()
    cur.close()
    conn.close()
    if not deleted:
        raise HTTPException(status_code=404, detail="Dataset not found")
    return {"id": deleted[0], "message": "Dataset deleted"}

