import os
import uuid
import boto3
from botocore.exceptions import ClientError
from werkzeug.utils import secure_filename
from config import Config

class StorageManager:
    def __init__(self, app=None):
        self.storage_type = Config.STORAGE_TYPE
        if self.storage_type == 's3':
            self.s3_client = boto3.client(
                's3',
                aws_access_key_id=Config.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=Config.AWS_SECRET_ACCESS_KEY,
                region_name=Config.AWS_REGION
            )
            self.bucket_name = Config.S3_BUCKET_NAME
        else:
            self.local_path = Config.LOCAL_STORAGE_PATH
            if not os.path.exists(self.local_path):
                os.makedirs(self.local_path)

    def save_file(self, file_obj) -> str:
        """Saves a file and returns the unique storage key"""
        filename = secure_filename(file_obj.filename)
        # Generate a unique key to prevent overwriting files with the same name
        unique_key = f"{uuid.uuid4().hex}_{filename}"
        
        if self.storage_type == 's3':
            try:
                self.s3_client.upload_fileobj(
                    file_obj,
                    self.bucket_name,
                    unique_key,
                    ExtraArgs={'ContentType': file_obj.content_type}
                )
            except ClientError as e:
                print(f"Error uploading to S3: {e}")
                raise e
        else:
            file_path = os.path.join(self.local_path, unique_key)
            file_obj.save(file_path)
            
        return unique_key

    def get_file_url(self, storage_key, original_filename):
        """Generates a presigned URL for S3 or a local route URL for local storage"""
        if self.storage_type == 's3':
            try:
                url = self.s3_client.generate_presigned_url(
                    'get_object',
                    Params={
                        'Bucket': self.bucket_name,
                        'Key': storage_key,
                        'ResponseContentDisposition': f'attachment; filename="{original_filename}"'
                    },
                    ExpiresIn=3600
                )
                return url
            except ClientError as e:
                print(f"Error generating presigned URL: {e}")
                return None
        else:
            # We'll serve it via a custom Flask route for local mocking
            return f"/download/{storage_key}"

    def delete_file(self, storage_key):
        if self.storage_type == 's3':
            try:
                self.s3_client.delete_object(Bucket=self.bucket_name, Key=storage_key)
            except ClientError as e:
                print(f"Error deleting from S3: {e}")
                raise e
        else:
            file_path = os.path.join(self.local_path, storage_key)
            if os.path.exists(file_path):
                os.remove(file_path)

storage = StorageManager()
