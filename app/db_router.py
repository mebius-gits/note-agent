class DatabaseRouter:
    """
    A router to control all database operations on models
    """

    def db_for_read(self, model, **hints):
        """Suggest the database to read from"""
        if model._meta.app_label == 'app' and model.__name__ == 'AgentNote':
            return 'postgres'
        return 'default'

    def db_for_write(self, model, **hints):
        """Suggest the database to write to"""
        if model._meta.app_label == 'app' and model.__name__ == 'AgentNote':
            return 'postgres'
        return 'default'

    def allow_relation(self, obj1, obj2, **hints):
        """Allow relations if models are in the same app"""
        db_set = {'default', 'postgres'}
        if obj1._state.db in db_set and obj2._state.db in db_set:
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        """Ensure that certain apps' models get created on the right database"""
        if db == 'postgres':
            # Only migrate AgentNote to postgres
            return model_name == 'agentnote'
        elif db == 'default':
            # Migrate everything except AgentNote to default
            return model_name != 'agentnote'
        return False