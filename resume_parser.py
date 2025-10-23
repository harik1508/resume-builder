#resume_parser.py

import io
from unstructured.partition.auto import partition
from fastapi import UploadFile, HTTPException

# Maximum file size set to 5MB in bytes
MAX_FILE_SIZE = 5 * 1024 * 1024

async def extract_text_from_resume(file: UploadFile) -> str:
    """
    Extracts raw text using the unstructured library, which handles multiple formats.
    """
    # 1. Validate file size
    if file.size > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413, 
            detail=f"File size exceeds the {MAX_FILE_SIZE / 1024 / 1024}MB limit."
        )

    try:
        # 2. Use 'unstructured' to partition the file in memory
        contents = await file.read()
        elements = partition(file=io.BytesIO(contents))
        return "\n\n".join([str(el) for el in elements])
    
    except Exception as e:
        raise HTTPException(
            status_code=500, 
            detail=f"Failed to parse the file with unstructured. Error: {e}"
        )
    finally:
        await file.close()