"""
RAG (Retrieval-Augmented Generation) engine using ChromaDB for vector storage.
Handles document embeddings and similarity search for context-aware analysis.
"""

import logging
from typing import List, Dict, Optional
import chromadb
from chromadb.config import Settings
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter


from config.settings import settings

logger = logging.getLogger(__name__)


class RAGEngine:
    """Handles vector embeddings and similarity search for documents."""
    
    def __init__(self):
        # Initialize ChromaDB
        self.client = chromadb.PersistentClient(
            path=settings.VECTOR_STORE_PATH,
            settings=Settings(
                anonymized_telemetry=False,
                allow_reset=True
            )
        )
        
        # Get or create collection
        self.collection = self.client.get_or_create_collection(
            name="compliance_documents",
            metadata={"description": "Policy and compliance documents"}
        )
        
        # Initialize OpenAI embeddings
        self.embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            api_key=settings.OPENAI_API_KEY
        )
        
        # Text splitter for chunking documents
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        logger.info("RAG Engine initialized")
    
    def add_document(self, doc_id: str, content: str, metadata: Dict) -> None:
        """
        Add document to vector store with embeddings.
        
        Args:
            doc_id: Unique document identifier
            content: Full text content
            metadata: Document metadata (name, type, etc.)
        """
        try:
            # Split document into chunks
            chunks = self.text_splitter.split_text(content)
            logger.info(f"Split document {doc_id} into {len(chunks)} chunks")
            
            # Generate embeddings for each chunk
            chunk_embeddings = self.embeddings.embed_documents(chunks)
            
            # Prepare data for ChromaDB
            chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
            chunk_metadatas = [
                {
                    **metadata,
                    "doc_id": doc_id,
                    "chunk_index": i,
                    "chunk_total": len(chunks)
                }
                for i in range(len(chunks))
            ]
            
            # Add to ChromaDB
            self.collection.add(
                ids=chunk_ids,
                embeddings=chunk_embeddings,
                documents=chunks,
                metadatas=chunk_metadatas
            )
            
            logger.info(f"Added document {doc_id} to vector store")
            
        except Exception as e:
            logger.error(f"Error adding document {doc_id} to vector store: {e}")
            raise
    
    def update_document(self, doc_id: str, content: str, metadata: Dict) -> None:
        """
        Update document in vector store.
        Deletes old chunks and adds new ones.
        """
        try:
            # Delete existing chunks
            self.delete_document(doc_id)
            
            # Add updated document
            self.add_document(doc_id, content, metadata)
            
            logger.info(f"Updated document {doc_id} in vector store")
            
        except Exception as e:
            logger.error(f"Error updating document {doc_id}: {e}")
            raise
    
    def delete_document(self, doc_id: str) -> None:
        """Delete all chunks of a document from vector store."""
        try:
            # Query for all chunks of this document
            results = self.collection.get(
                where={"doc_id": doc_id}
            )
            
            if results['ids']:
                self.collection.delete(ids=results['ids'])
                logger.info(f"Deleted {len(results['ids'])} chunks for document {doc_id}")
            
        except Exception as e:
            logger.error(f"Error deleting document {doc_id}: {e}")
    
    def search_similar_documents(self, query: str, top_k: int = 5,
                                 filter_metadata: Optional[Dict] = None) -> List[Dict]:
        """
        Search for similar document chunks using semantic similarity.
        
        Args:
            query: Search query text
            top_k: Number of top results to return
            filter_metadata: Optional metadata filters
            
        Returns:
            List of similar documents with metadata and scores
        """
        try:
            # Generate query embedding
            query_embedding = self.embeddings.embed_query(query)
            
            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=filter_metadata,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            similar_docs = []
            for i in range(len(results['ids'][0])):
                similar_docs.append({
                    "chunk_id": results['ids'][0][i],
                    "content": results['documents'][0][i],
                    "metadata": results['metadatas'][0][i],
                    "similarity_score": 1 - results['distances'][0][i]  # Convert distance to similarity
                })
            
            logger.info(f"Found {len(similar_docs)} similar documents")
            return similar_docs
            
        except Exception as e:
            logger.error(f"Error searching similar documents: {e}")
            return []
    
    def get_document_chunks(self, doc_id: str) -> List[Dict]:
        """Retrieve all chunks for a specific document."""
        try:
            results = self.collection.get(
                where={"doc_id": doc_id},
                include=["documents", "metadatas"]
            )
            
            chunks = []
            for i in range(len(results['ids'])):
                chunks.append({
                    "chunk_id": results['ids'][i],
                    "content": results['documents'][i],
                    "metadata": results['metadatas'][i]
                })
            
            return chunks
            
        except Exception as e:
            logger.error(f"Error retrieving chunks for document {doc_id}: {e}")
            return []
    
    def search_with_context(self, query: str, doc_id: str, top_k: int = 3) -> List[Dict]:
        """
        Search for similar content within a specific document context.
        Useful for finding related sections within the same or related documents.
        """
        try:
            # First, get the document's metadata
            doc_chunks = self.get_document_chunks(doc_id)
            if not doc_chunks:
                return []
            
            doc_name = doc_chunks[0]['metadata'].get('name', '')
            
            # Search across all documents
            all_results = self.search_similar_documents(query, top_k=top_k * 2)
            
            # Filter to prioritize same document and related ones
            context_results = []
            for result in all_results:
                if result['metadata'].get('doc_id') == doc_id:
                    result['relevance_boost'] = 1.2  # Boost same document
                elif doc_name in result['metadata'].get('name', ''):
                    result['relevance_boost'] = 1.1  # Boost related documents
                else:
                    result['relevance_boost'] = 1.0
                
                result['adjusted_score'] = result['similarity_score'] * result['relevance_boost']
                context_results.append(result)
            
            # Sort by adjusted score and return top_k
            context_results.sort(key=lambda x: x['adjusted_score'], reverse=True)
            return context_results[:top_k]
            
        except Exception as e:
            logger.error(f"Error searching with context: {e}")
            return []
    
    def get_collection_stats(self) -> Dict:
        """Get statistics about the vector store collection."""
        try:
            count = self.collection.count()
            
            # Get sample of metadata to analyze
            sample = self.collection.get(limit=100, include=["metadatas"])
            
            unique_docs = set()
            doc_types = {}
            
            for metadata in sample['metadatas']:
                doc_id = metadata.get('doc_id')
                if doc_id:
                    unique_docs.add(doc_id)
                
                doc_type = metadata.get('type', 'unknown')
                doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
            
            return {
                "total_chunks": count,
                "unique_documents": len(unique_docs),
                "document_types": doc_types
            }
            
        except Exception as e:
            logger.error(f"Error getting collection stats: {e}")
            return {}