class SecondaryDatabaseRouter:
    def db_for_read(self, model, **hints):
        if model._meta.app_label == 'control_tablas': 
            return 'secondary'
        return None

    def db_for_write(self, model, **hints):
        if model._meta.app_label == 'control_tablas':
            return 'secondary'
        return None

    def allow_relation(self, obj1, obj2, **hints):
        db_set = {'secondary'}
        if obj1._state.db in db_set and obj2._state.db in db_set:
            return True
        return None

    def allow_migrate(self, db, app_label, model_name=None, **hints):
        return False