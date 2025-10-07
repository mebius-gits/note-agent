from django.db import models
from django.contrib.auth.models import User


class AgentNote(models.Model):
    """
    Django model for storing notes with vector embeddings for RAG functionality.
    This model matches the PostgreSQL schema with pgvector extension.
    """
    id = models.AutoField(primary_key=True)
    user = models.ForeignKey(User, on_delete=models.CASCADE, db_column='user_id')
    title = models.TextField()
    content = models.TextField()
    note_id = models.IntegerField(null=True, blank=True)  # Optional reference to regular Note
    create_time = models.DateTimeField(auto_now_add=True)
    update_time = models.DateTimeField(auto_now=True)
    
    # Vector embedding field - uses PostgreSQL vector type
    # Note: This will be handled as a custom field for pgvector
    embed = models.JSONField(
        help_text="Vector embedding for semantic search (3072 dimensions)",
        null=True,
        blank=True
    )
    
    class Meta:
        db_table = 'user_notes'
        app_label = 'app'
        indexes = [
            models.Index(fields=['user', 'create_time']),
            models.Index(fields=['user', 'update_time']),
        ]
    
    def __str__(self):
        return f"{self.title} (User: {self.user.username})"
    
    @property
    def embedding_dimension(self):
        """Return the dimension of the embedding vector"""
        return len(self.embed) if self.embed else 0
    
    @property 
    def embedding(self):
        """Alias for embed field to maintain compatibility"""
        return self.embed
        
    @embedding.setter
    def embedding(self, value):
        """Setter for embedding alias"""
        self.embed = value