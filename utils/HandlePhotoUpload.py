from gridfs import GridFS


class HandlePhotoUpload(GridFS):
    def read(self, file_id):
        return self.get(file_id).read()
