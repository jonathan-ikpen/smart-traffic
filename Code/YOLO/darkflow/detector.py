import tkinter as tk
from tkinter import filedialog, Label, Button, Frame, messagebox
from PIL import Image, ImageTk
import os
import cv2
import numpy as np
from vehicle_detection_2 import detectVehicles

class VehicleDetectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vehicle Detection - Smart Traffic")
        self.root.configure(bg="#e7e7e7")
        self.root.geometry("900x700")
        self.root.resizable(True, True)

        self.selected_image_path = None
        self.output_image_path = None
        self.summary = ""

        # Title
        title = Label(root, text="Vehicle Detection", font=("Segoe UI", 28, "bold"), fg="#000", bg="#e7e7e7")
        title.pack(pady=20)

        # Images display area (side by side)
        self.images_row = Frame(root, bg="#e7e7e7")
        self.images_row.pack(pady=10)

        self.img_frame = Frame(self.images_row, bg="#e7e7e7", bd=2, relief="groove")
        self.img_frame.pack(side="left", padx=20)
        self.img_label = Label(self.img_frame, bg="#e7e7e7")
        self.img_label.pack()

        self.out_frame = Frame(self.images_row, bg="#e7e7e7", bd=2, relief="groove")
        self.out_frame.pack(side="left", padx=20)
        self.out_label = Label(self.out_frame, bg="#e7e7e7")
        self.out_label.pack()

        # Buttons
        btn_frame = Frame(root, bg="#e7e7e7")
        btn_frame.pack(pady=15)
        self.select_btn = Button(btn_frame, text="Select Image", font=("Segoe UI", 14), bg="#00adb5", fg="white", command=self.select_image, width=14)
        self.select_btn.grid(row=0, column=0, padx=10)
        self.detect_btn = Button(btn_frame, text="Run Detection", font=("Segoe UI", 14), bg="#393e46", fg="white", command=self.run_detection, width=14)
        self.detect_btn.grid(row=0, column=1, padx=10)
        self.quit_btn = Button(btn_frame, text="Quit", font=("Segoe UI", 14), bg="#ff5722", fg="white", command=root.quit, width=14)
        self.quit_btn.grid(row=0, column=2, padx=10)

        # Summary area
        self.summary_label = Label(root, text="No image selected.", font=("Segoe UI", 14), fg="#333", bg="#f7f7f7", justify="left", anchor="w")
        self.summary_label.pack(fill="x", padx=30, pady=10)

    def select_image(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image files", "*.jpg *.png *.jpeg")])
        if file_path:
            self.selected_image_path = file_path
            img = Image.open(file_path)
            img.thumbnail((500, 350))
            img_tk = ImageTk.PhotoImage(img)
            self.img_label.config(image=img_tk)
            self.img_label.image = img_tk
            self.out_label.config(image="")
            self.summary_label.config(text="Selected: " + os.path.basename(file_path))
            self.output_image_path = None
            self.summary = ""

    def run_detection(self):
        if not self.selected_image_path:
            messagebox.showwarning("No Image", "Please select an image first.")
            return
        filename = os.path.basename(self.selected_image_path)
        # Copy selected image to test_images folder if not already there
        test_img_path = os.path.join(os.getcwd(), "test_images", filename)
        if os.path.abspath(self.selected_image_path) != os.path.abspath(test_img_path):
            import shutil
            shutil.copy(self.selected_image_path, test_img_path)
        # Run detection and get vehicle counts
        vehicle_counts = detectVehicles(filename)
        output_path = os.path.join(os.getcwd(), "output_images", "output_" + filename)
        if os.path.exists(output_path):
            out_img = Image.open(output_path)
            out_img.thumbnail((500, 350))
            out_img_tk = ImageTk.PhotoImage(out_img)
            self.out_label.config(image=out_img_tk)
            self.out_label.image = out_img_tk
            summary = "Vehicle Count Summary:\n"
            for k, v in vehicle_counts.items():
                summary += f"{k.title()}: {v}\n"
            self.summary_label.config(text=summary)
        else:
            self.summary_label.config(text="Detection failed or output not found.")

    # count_vehicles is no longer needed since detectVehicles returns actual counts


if __name__ == "__main__":
    root = tk.Tk()
    app = VehicleDetectionApp(root)
    root.mainloop()