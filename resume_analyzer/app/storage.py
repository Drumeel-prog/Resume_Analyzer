"""
Storage abstraction layer.

Every route that saves, deletes, or serves an uploaded resume goes through
this module instead of touching the filesystem directly. That means the
actual storage location - local disk today; AWS S3, Cloudinary, Firebase
Storage, or Azure Blob Storage tomorrow - can be swapped by adding one new
class here, with zero changes to routes or templates.

To add a new backend later:
    1. Subclass StorageBackend and implement save() / delete() / resolve() / exists().
    2. Register it in get_storage() below, keyed by a STORAGE_BACKEND value.
    3. Configure it via environment variables (bucket names, keys, regions,
       etc.) - never hardcode credentials or paths.
"""
import os
from abc import ABC, abstractmethod
from datetime import datetime
from werkzeug.utils import secure_filename


class StorageBackend(ABC):
    """Common interface every storage backend must implement"""

    @abstractmethod
    def save(self, file_obj, original_filename):
        """
        Persist an uploaded file.
        Returns a storage key - an opaque string used later to retrieve or
        delete the file. Callers must not assume it's a local path.
        """
        raise NotImplementedError

    @abstractmethod
    def delete(self, key):
        """Delete a previously saved file. Returns True if a file was removed."""
        raise NotImplementedError

    @abstractmethod
    def resolve(self, key):
        """
        Resolve a storage key into something usable for download.
        Returns a dict: {'type': 'local_path' | 'url', 'value': str}
          - 'local_path': pass directly to Flask's send_file()
          - 'url'       : redirect the browser to it (remote backends)
        """
        raise NotImplementedError

    @abstractmethod
    def exists(self, key):
        """Check whether a file still exists for the given key"""
        raise NotImplementedError


class LocalStorageBackend(StorageBackend):
    """Default backend: stores files on local disk under UPLOAD_FOLDER"""

    def __init__(self, upload_folder):
        self.upload_folder = upload_folder
        os.makedirs(self.upload_folder, exist_ok=True)

    def save(self, file_obj, original_filename):
        safe_name = secure_filename(original_filename)
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S_')
        unique_name = timestamp + safe_name
        full_path = os.path.join(self.upload_folder, unique_name)
        file_obj.save(full_path)
        return full_path  # storage key == local path for this backend

    def delete(self, key):
        if key and os.path.exists(key):
            os.remove(key)
            return True
        return False

    def resolve(self, key):
        return {'type': 'local_path', 'value': key}

    def exists(self, key):
        return bool(key) and os.path.exists(key)


# ---------------------------------------------------------------------
# Future cloud backends live here as new classes implementing the same
# StorageBackend interface. Sketch (not implemented / not wired up):
#
# class S3StorageBackend(StorageBackend):
#     def __init__(self, bucket_name, region):
#         import boto3
#         self.bucket = bucket_name
#         self.client = boto3.client('s3', region_name=region)
#
#     def save(self, file_obj, original_filename):
#         import uuid
#         key = f"resumes/{uuid.uuid4().hex}_{secure_filename(original_filename)}"
#         self.client.upload_fileobj(file_obj, self.bucket, key)
#         return key
#
#     def delete(self, key):
#         self.client.delete_object(Bucket=self.bucket, Key=key)
#         return True
#
#     def resolve(self, key):
#         url = self.client.generate_presigned_url(
#             'get_object', Params={'Bucket': self.bucket, 'Key': key}, ExpiresIn=300
#         )
#         return {'type': 'url', 'value': url}
#
#     def exists(self, key):
#         try:
#             self.client.head_object(Bucket=self.bucket, Key=key)
#             return True
#         except Exception:
#             return False
#
# Note: ResumeAnalyzer currently reads files from a local path during
# analysis. A remote backend would need to download to a temp file (or
# stream bytes) before calling analyzer.analyze() - a small addition to
# make when that backend is actually implemented.
# ---------------------------------------------------------------------


_storage_instance = None


def get_storage():
    """
    Storage factory. Reads STORAGE_BACKEND from app config to decide which
    backend to use. Cached as a singleton for the life of the process.
    """
    global _storage_instance
    if _storage_instance is not None:
        return _storage_instance

    from flask import current_app
    backend_name = current_app.config.get('STORAGE_BACKEND', 'local')

    if backend_name == 'local':
        _storage_instance = LocalStorageBackend(current_app.config['UPLOAD_FOLDER'])
    else:
        raise ValueError(
            f"Unknown STORAGE_BACKEND '{backend_name}'. "
            "Implement and register a backend for it in app/storage.py."
        )

    return _storage_instance
