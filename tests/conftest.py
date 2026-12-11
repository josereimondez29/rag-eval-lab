import pytest

from rag.ingest import CORPUS_DIR, build_index
from rag.retrieve import Retriever


@pytest.fixture(scope="session")
def index_dir(tmp_path_factory):
    path = tmp_path_factory.mktemp("index")
    build_index(CORPUS_DIR, path)
    return path


@pytest.fixture(scope="session")
def retriever(index_dir):
    return Retriever(index_dir)
