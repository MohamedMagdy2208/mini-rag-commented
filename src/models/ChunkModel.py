"""MongoDB operations for extracted text chunks."""

from .BaseDataModel import BaseDataModel
from .db_schemes import DataChunk
from .enums.DataBaseEnum import DataBaseEnum
from bson.objectid import ObjectId
from pymongo import InsertOne

class ChunkModel(BaseDataModel):
    """Store chunks used later to build vector-database records."""

    def __init__(self, db_client: object):
        """Select the chunks collection."""
        super().__init__(db_client=db_client)
        self.collection = self.db_client[DataBaseEnum.COLLECTION_CHUNK_NAME.value]

    @classmethod
    async def create_instance(cls, db_client: object):
        """Construct the model and create its indexes when absent."""
        instance = cls(db_client)
        await instance.init_collection()
        return instance

    async def init_collection(self):
        """Create the project lookup index on first collection use."""
        all_collections = await self.db_client.list_collection_names()
        if DataBaseEnum.COLLECTION_CHUNK_NAME.value not in all_collections:
            self.collection = self.db_client[DataBaseEnum.COLLECTION_CHUNK_NAME.value]
            indexes = DataChunk.get_indexes()
            for index in indexes:
                await self.collection.create_index(
                    index["key"],
                    name=index["name"],
                    unique=index["unique"]
                )

    async def create_chunk(self, chunk: DataChunk):
        """Insert one chunk and return it with its generated MongoDB ID."""
        result = await self.collection.insert_one(chunk.dict(by_alias=True, exclude_unset=True))
        chunk._id = result.inserted_id
        return chunk

    async def get_chunk(self, chunk_id: str):
        """Return one chunk by hexadecimal ObjectId string, or ``None``."""
        result = await self.collection.find_one({
            "_id": ObjectId(chunk_id)
        })

        if result is None:
            return None
        
        return DataChunk(**result)

    async def insert_many_chunks(self, chunks: list, batch_size: int=100):
        """Insert chunks in bounded batches and return the requested count.

        Batching limits the size of each MongoDB bulk-write command. The return
        value is ``len(chunks)`` after all writes complete successfully.
        """

        for i in range(0, len(chunks), batch_size):
            batch = chunks[i:i+batch_size]

            # InsertOne objects describe operations without running them yet;
            # bulk_write sends the whole batch in one database round trip.
            operations = [
                InsertOne(chunk.dict(by_alias=True, exclude_unset=True))
                for chunk in batch
            ]

            await self.collection.bulk_write(operations)
        
        return len(chunks)

    async def delete_chunks_by_project_id(self, project_id: ObjectId):
        """Delete every chunk for a project and return the deleted count."""
        result = await self.collection.delete_many({
            "chunk_project_id": project_id
        })

        return result.deleted_count
    
    async def get_poject_chunks(self, project_id: ObjectId, page_no: int=1, page_size: int=50):
        """Return a page of project chunks for memory-bounded indexing.

        The method name's ``poject`` spelling is part of the existing API and
        is preserved so its route caller continues to work.
        """
        records = await self.collection.find({
                    "chunk_project_id": project_id
                }).skip(
                    (page_no-1) * page_size
                ).limit(page_size).to_list(length=None)

        return [
            DataChunk(**record)
            for record in records
        ]

