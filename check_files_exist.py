import os

files_to_check = [
    'static/images/uploads/hoahong.jpg',
    'static/images/uploads/unnamed_1768784100.jpg',
    'static/images/uploads/hoacuc.jpg',
    'static/images/uploads/hoalan.jpg',
    'static/images/uploads/hoaly.jpg'
]

for file_path in files_to_check:
    full_path = os.path.join('app', file_path)
    exists = os.path.exists(full_path)
    print(f'{file_path}: {"TỒN TẠI" if exists else "KHÔNG TỒN TẠI"}')