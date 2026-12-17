from fastapi import APIRouter, BackgroundTasks, UploadFile, status

from app.database import SessionDep
from app.models import Document
from app.schemas import DocumentOut, ErrorResponse
from app.services import documents as service

router = APIRouter(prefix="/documents", tags=["documents"])

NOT_FOUND = {404: {"model": ErrorResponse}}


@router.post(
    "",
    response_model=DocumentOut,
    status_code=status.HTTP_202_ACCEPTED,
    responses={code: {"model": ErrorResponse} for code in (413, 415, 422)},
)
async def upload_document(
    file: UploadFile, session: SessionDep, background_tasks: BackgroundTasks
) -> Document:
    """Accept a file and read it in the background.

    Poll `GET /documents/{id}` until `status` is `ready` or `failed`.
    """
    filename, data = await service.read_upload(file)
    document = await service.create_document(session, filename, len(data))
    background_tasks.add_task(service.process_document, document.id, filename, data)
    return document


@router.get("", response_model=list[DocumentOut])
async def list_documents(session: SessionDep) -> list[Document]:
    return await service.list_documents(session)


@router.get("/{document_id}", response_model=DocumentOut, responses=NOT_FOUND)
async def get_document(document_id: int, session: SessionDep) -> Document:
    return await service.get_document(session, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND)
async def delete_document(document_id: int, session: SessionDep) -> None:
    await service.delete_document(session, document_id)
