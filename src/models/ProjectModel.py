"""MongoDB operations for project records."""

from .BaseDataModel import BaseDataModel
from .db_schemes import Project
from .enums.DataBaseEnum import DataBaseEnum

class ProjectModel(BaseDataModel):
    """Persist and retrieve :class:`Project` documents."""

    def __init__(self, db_client: object):
        """Select the projects collection without querying it yet."""
        super().__init__(db_client=db_client)
        self.collection = self.db_client[DataBaseEnum.COLLECTION_PROJECT_NAME.value]

    @classmethod
    async def create_instance(cls, db_client: object):
        """Construct the model and ensure its MongoDB indexes exist."""
        instance = cls(db_client)
        await instance.init_collection()
        return instance

    async def init_collection(self):
        """Create declared indexes the first time the collection is used.

        MongoDB creates the collection automatically when its first index or
        document is written, so no separate create-collection call is needed.
        """
        all_collections = await self.db_client.list_collection_names()
        if DataBaseEnum.COLLECTION_PROJECT_NAME.value not in all_collections:
            self.collection = self.db_client[DataBaseEnum.COLLECTION_PROJECT_NAME.value]
            indexes = Project.get_indexes()
            for index in indexes:
                await self.collection.create_index(
                    index["key"],
                    name=index["name"],
                    unique=index["unique"]
                )


    async def create_project(self, project: Project):
        """Insert a validated project and copy MongoDB's new ID onto it."""
        result = await self.collection.insert_one(project.dict(by_alias=True, exclude_unset=True))
        project.id = result.inserted_id

        return project

    async def get_project_or_create_one(self, project_id: str):
        """Return an existing external project ID or create it on first use."""
        record = await self.collection.find_one({
            "project_id": project_id
        })

        if record is None:
            # Several routes use this convenience behavior, so looking up an
            # unknown project ID has the side effect of inserting a record.
            project = Project(project_id=project_id)
            project = await self.create_project(project=project)

            return project
        
        return Project(**record)

    async def get_all_projects(self, page: int=1, page_size: int=10):
        """Return one page of projects and the calculated total page count."""

        # Count first because MongoDB cursors do not include total matches.
        total_documents = await self.collection.count_documents({})

        # Integer division gives complete pages; a remainder needs one more.
        total_pages = total_documents // page_size
        if total_documents % page_size > 0:
            total_pages += 1

        # ``skip`` moves past earlier pages and ``limit`` caps this page.
        cursor = self.collection.find().skip( (page-1) * page_size ).limit(page_size)
        projects = []
        async for document in cursor:
            projects.append(
                Project(**document)
            )

        return projects, total_pages
