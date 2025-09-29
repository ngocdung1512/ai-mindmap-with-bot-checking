import os

# Danh sách các thư mục cần bỏ qua
EXCLUDED_DIRS = {"node_modules", "__pycache__", '.git'}

def print_tree(start_path, prefix=""):
    try:
        items = sorted(os.listdir(start_path))
    except PermissionError:
        return  # Bỏ qua nếu không có quyền truy cập

    for index, item in enumerate(items):
        path = os.path.join(start_path, item)
        if item in EXCLUDED_DIRS:
            continue  # Bỏ qua thư mục không mong muốn

        connector = "└── " if index == len(items) - 1 else "├── "
        print(prefix + connector + item)

        if os.path.isdir(path):
            extension = "    " if index == len(items) - 1 else "│   "
            print_tree(path, prefix + extension)

if __name__ == "__main__":
    root_dir = r"C:\Users\ADMIN\OneDrive\Máy tính\ai-mindmap"
    print(root_dir)
    print_tree(root_dir)


# import os

# # Các phần mở rộng được xem là "file code chính"
# PHAN_MO_RONG_HOP_LE = ('.py', '.js', '.html', '.css', '.ts', '.json')

# # Các thư mục cần bỏ qua
# THU_MUC_BO_QUA = ('__pycache__', 'node_modules', '.git', '.vscode', '.idea')

# def in_cay_code(duong_dan, muc=0):
#     try:
#         danh_sach = sorted(os.listdir(duong_dan))
#     except PermissionError:
#         return  # Bỏ qua nếu không có quyền truy cập

#     for ten in danh_sach:
#         if ten in THU_MUC_BO_QUA or ten.startswith('.'):
#             continue  # Bỏ qua thư mục hoặc file ẩn

#         duong_dan_day_du = os.path.join(duong_dan, ten)
#         prefix = "│   " * muc + ("├── " if os.path.isdir(duong_dan_day_du) else "└── ")

#         if os.path.isdir(duong_dan_day_du):
#             print(prefix + ten)
#             in_cay_code(duong_dan_day_du, muc + 1)
#         elif ten.endswith(PHAN_MO_RONG_HOP_LE):
#             print(prefix + ten)

# # Thay đường dẫn này bằng thư mục gốc của dự án AI-MINDMAP
# duong_dan_du_an = r"C:\Users\ADMIN\OneDrive\Máy tính\ai-mindmap"  
# in_cay_code(duong_dan_du_an)


# import os

# def print_file_paths(root_dir):
#     excluded_dirs = {'__pycache__', 'node_modules', '.git'}

#     for foldername, subfolders, filenames in os.walk(root_dir):
#         # Lọc bỏ các thư mục không mong muốn
#         subfolders[:] = [d for d in subfolders if d not in excluded_dirs]

#         for filename in filenames:
#             full_path = os.path.join(foldername, filename)
#             print(full_path)

# # Thay đổi đường dẫn này thành thư mục gốc của dự án bạn
# project_root = r"C:\Users\ADMIN\OneDrive\Máy tính\ai-mindmap"
# print_file_paths(project_root)