# ============================================================
# File Management Routes
# ============================================================
from fastapi import APIRouter, HTTPException, File, UploadFile
from typing import List, Dict
import os
import csv

from api.settings_state import current_settings
from api.models import FileInfo, FilePreviewResponse, DirectoryListResponse
from api.websocket_manager import ws_manager

router = APIRouter(prefix="/api/files", tags=["files"])


@router.get("/list", response_model=DirectoryListResponse)
async def list_files():
    """List all CSV files in output directory"""
    output_dir = current_settings.data_dir

    if not os.path.exists(output_dir):
        return DirectoryListResponse(files=[], total_files=0)

    files_info: List[FileInfo] = []

    for filename in os.listdir(output_dir):
        if filename.endswith(".csv"):
            filepath = os.path.join(output_dir, filename)
            
            try:
                # Get file size
                size_bytes = os.path.getsize(filepath)

                # Count rows
                rows = 0
                with open(filepath, 'r', encoding='utf-8') as f:
                    rows = sum(1 for _ in f) - 1  # -1 for header

                # Determine file type and category
                file_type = "unknown"
                category = "unknown"

                if "_products.csv" in filename:
                    file_type = "products"
                    category = filename.replace("_products.csv", "")
                elif "_processed_urls.csv" in filename:
                    file_type = "processed_urls"
                    category = filename.replace("_processed_urls.csv", "")
                elif "_failed_urls.csv" in filename:
                    file_type = "failed_urls"
                    category = filename.replace("_failed_urls.csv", "")
                elif "_reviews.csv" in filename:
                    file_type = "reviews"
                    category = filename.replace("_reviews.csv", "")

                files_info.append(FileInfo(
                    filename=filename,
                    path=filepath,
                    size_bytes=size_bytes,
                    rows=rows,
                    category=category,
                    file_type=file_type,
                ))

            except Exception as e:
                print(f"Error reading {filename}: {e}")
                continue

    return DirectoryListResponse(
        files=files_info,
        total_files=len(files_info)
    )


@router.get("/preview/{filename}", response_model=FilePreviewResponse)
async def preview_file(filename: str):
    """Get preview of a CSV file (first 10 rows)"""
    try:
        print(f"DEBUG: Attempting to preview {filename}")
        filepath = os.path.join(current_settings.data_dir, filename)
        print(f"DEBUG: filepath = {filepath}")

        if not os.path.exists(filepath):
            raise HTTPException(status_code=404, detail="File not found")

        if not filename.endswith(".csv"):
            raise HTTPException(status_code=400, detail="Only CSV files supported")

        headers = []
        rows = []

        print(f"DEBUG: Opening file...")
        with open(filepath, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames or []
            print(f"DEBUG: headers = {headers}")

            for i, row in enumerate(reader):
                if i >= 10:  # Limit to 10 rows
                    break
                rows.append(dict(row))
        
        print(f"DEBUG: Got {len(rows)} rows")

        # Count total rows
        total_rows = sum(1 for _ in open(filepath, encoding='utf-8')) - 1
        print(f"DEBUG: total_rows = {total_rows}")

        response = FilePreviewResponse(
            filename=filename,
            headers=list(headers),
            total_rows=total_rows,
            preview_rows=rows,
        )
        print(f"DEBUG: Created response successfully")
        return response

    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"Error reading file: {str(e)}")


@router.delete("/delete/{filename}")
async def delete_file(filename: str):
    """Delete a CSV file"""
    filepath = os.path.join(current_settings.data_dir, filename)

    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")

    try:
        os.remove(filepath)
        await ws_manager.log_info(f"Deleted file: {filename}")
        return {"status": "deleted", "filename": filename}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error deleting file: {str(e)}")


@router.get("/download/{filename}")
async def download_file(filename: str):
    """Download a CSV file"""
    from fastapi.responses import FileResponse

    filepath = os.path.join(current_settings.data_dir, filename)

    if not os.path.exists(filepath):
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(
        filepath,
        media_type="text/csv",
        filename=filename,
    )


@router.get("/stats")
async def get_file_statistics():
    """Get statistics about all files"""
    output_dir = current_settings.data_dir

    if not os.path.exists(output_dir):
        return {
            "total_files": 0,
            "total_size_mb": 0.0,
            "categories": {},
        }

    stats = {
        "total_files": 0,
        "total_size_bytes": 0,
        "categories": {},
    }

    for filename in os.listdir(output_dir):
        if filename.endswith(".csv"):
            filepath = os.path.join(output_dir, filename)
            size = os.path.getsize(filepath)

            stats["total_files"] += 1
            stats["total_size_bytes"] += size

            # Extract category
            for prefix in ["_products", "_reviews", "_processed_urls", "_failed_urls"]:
                if prefix in filename:
                    category = filename.replace(prefix + ".csv", "")
                    if category not in stats["categories"]:
                        stats["categories"][category] = {"files": 0, "size_bytes": 0}
                    stats["categories"][category]["files"] += 1
                    stats["categories"][category]["size_bytes"] += size
                    break

    stats["total_size_mb"] = round(stats["total_size_bytes"] / (1024 * 1024), 2)
    return stats
