import tkinter as tk
from tkinter import filedialog, Label, Button, Frame, messagebox
from PIL import Image, ImageTk
import os
import cv2
import numpy as np
from vehicle_detection_2 import detectVehicles, tfnet
import threading
import time
import math


class SimpleTracker:
    """Lightweight IoU-based tracker to assign persistent IDs to detections.
    Not a full SORT implementation but suitable for unique counting across frames.
    """
    def __init__(self, iou_threshold=0.3, max_missed=30):
        self.next_id = 1
        self.tracks = {}  # id -> {bbox, label, missed}
        self.iou_threshold = iou_threshold
        self.max_missed = max_missed
        self.unique_ids = {}  # label -> set(ids)

    @staticmethod
    def iou(boxA, boxB):
        # boxes: (x1,y1,x2,y2)
        xA = max(boxA[0], boxB[0])
        yA = max(boxA[1], boxB[1])
        xB = min(boxA[2], boxB[2])
        yB = min(boxA[3], boxB[3])
        interW = max(0, xB - xA)
        interH = max(0, yB - yA)
        interArea = interW * interH
        boxAArea = max(0, boxA[2] - boxA[0]) * max(0, boxA[3] - boxA[1])
        boxBArea = max(0, boxB[2] - boxB[0]) * max(0, boxB[3] - boxB[1])
        denom = float(boxAArea + boxBArea - interArea)
        if denom <= 0:
            return 0.0
        return interArea / denom

    def update(self, detections):
        """detections: list of (x1,y1,x2,y2,label)
           returns list of tracks (id, bbox, label)
        """
        matches = {}
        used_dets = set()
        # Build IoU matrix between existing tracks and detections
        track_ids = list(self.tracks.keys())
        iou_matrix = []
        for tid in track_ids:
            row = []
            for det in detections:
                row.append(self.iou(self.tracks[tid]['bbox'], det[:4]))
            iou_matrix.append(row)

        # Greedy matching by highest IoU
        for _ in range(min(len(track_ids), len(detections))):
            best_val = 0
            best_t = None
            best_d = None
            for ti, tid in enumerate(track_ids):
                for di, det in enumerate(detections):
                    if di in used_dets or tid in matches:
                        continue
                    val = iou_matrix[ti][di]
                    # require same label to match
                    if val > best_val and det[4] == self.tracks[tid]['label']:
                        best_val = val
                        best_t = tid
                        best_d = di
            if best_val >= self.iou_threshold and best_t is not None:
                matches[best_t] = best_d
                used_dets.add(best_d)
            else:
                break

        # Update matched tracks
        for tid, di in matches.items():
            det = detections[di]
            self.tracks[tid]['bbox'] = det[:4]
            self.tracks[tid]['missed'] = 0

        # Increment missed for unmatched tracks
        for tid in list(self.tracks.keys()):
            if tid not in matches:
                self.tracks[tid]['missed'] += 1
                if self.tracks[tid]['missed'] > self.max_missed:
                    del self.tracks[tid]

        # Create new tracks for unmatched detections
        for di, det in enumerate(detections):
            if di in used_dets:
                continue
            bbox = det[:4]
            label = det[4]
            tid = self.next_id
            self.next_id += 1
            self.tracks[tid] = {'bbox': bbox, 'label': label, 'missed': 0}
            self.unique_ids.setdefault(label, set()).add(tid)

        # Return current active tracks
        out = []
        for tid, t in self.tracks.items():
            out.append((tid, t['bbox'], t['label']))
        return out

    def get_unique_counts(self):
        return {k: len(v) for k, v in self.unique_ids.items()}


class VehicleDetectionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vehicle Detection - Smart Traffic")
        self.root.configure(bg="#1f2937")
        self.root.geometry("1100x720")
        self.root.minsize(1000, 640)

        self.selected_image_path = None
        self.output_image_path = None
        self.summary = ""

        # Top banner / title
        banner = Frame(root, bg="#0b1724", height=80)
        banner.pack(fill="x")
        title = Label(banner, text="Smart Traffic — Vehicle Detection Dashboard", font=("Segoe UI", 20, "bold"), fg="#ffffff", bg="#0b1724")
        title.pack(padx=20, pady=18, anchor="w")

        # Main area: left = images, right = controls
        main = Frame(root, bg="#111827")
        main.pack(fill="both", expand=True, padx=12, pady=12)

        # Left column: images and timeline/stats
        left_col = Frame(main, bg="#0f1720")
        left_col.pack(side="left", fill="both", expand=True, padx=(0,12))

        # Image display row (original / annotated)
        images_row = Frame(left_col, bg="#0f1720")
        images_row.pack(fill="both", expand=True, pady=(6,10))

        self.img_frame = Frame(images_row, bg="#0f1720", bd=2, relief="ridge")
        self.img_frame.pack(side="left", fill="both", expand=True, padx=(6,6), pady=6)
        self.img_label = Label(self.img_frame, bg="#0b1220")
        self.img_label.pack(fill="both", expand=True, padx=6, pady=6)

        self.out_frame = Frame(images_row, bg="#0f1720", bd=2, relief="ridge")
        self.out_frame.pack(side="left", fill="both", expand=True, padx=(6,6), pady=6)
        self.out_label = Label(self.out_frame, bg="#0b1220")
        self.out_label.pack(fill="both", expand=True, padx=6, pady=6)

        # Bottom-left: live stats strip
        stats_strip = Frame(left_col, bg="#071027", height=80)
        stats_strip.pack(fill="x", pady=(6,0))
        self.fps_label = Label(stats_strip, text="FPS: 0", font=("Segoe UI", 12), fg="#9ca3af", bg="#071027")
        self.fps_label.pack(side="left", padx=12)
        self.active_tracks_label = Label(stats_strip, text="Active: 0", font=("Segoe UI", 12), fg="#9ca3af", bg="#071027")
        self.active_tracks_label.pack(side="left", padx=12)
        self.agg_label = Label(stats_strip, text="Aggregated: -", font=("Segoe UI", 12), fg="#9ca3af", bg="#071027")
        self.agg_label.pack(side="left", padx=12)

        # Right column: controls / presets / actions
        ctrl_col = Frame(main, bg="#0b1220", width=360)
        ctrl_col.pack(side="right", fill="y")

        # Presets card
        preset_card = Frame(ctrl_col, bg="#0b1220", bd=1, relief="groove")
        preset_card.pack(fill="x", padx=8, pady=(8,6))
        Label(preset_card, text="Presets", font=("Segoe UI", 12, "bold"), fg="#e5e7eb", bg="#0b1220").pack(anchor="w", padx=8, pady=6)
        pbtn_row = Frame(preset_card, bg="#0b1220")
        pbtn_row.pack(padx=8, pady=(0,8))
        self.p_acc = Button(pbtn_row, text="Accuracy", command=lambda: self.set_preset('accuracy'), bg="#0b84ff", fg="white", width=10)
        self.p_acc.pack(side="left", padx=6)
        self.p_bal = Button(pbtn_row, text="Balanced", command=lambda: self.set_preset('balanced'), bg="#10b981", fg="white", width=10)
        self.p_bal.pack(side="left", padx=6)
        self.p_fast = Button(pbtn_row, text="Fast", command=lambda: self.set_preset('fast'), bg="#f97316", fg="white", width=10)
        self.p_fast.pack(side="left", padx=6)

        # Image controls card (restore image workflow)
        img_card = Frame(ctrl_col, bg="#0b1220", bd=1, relief="groove")
        img_card.pack(fill="x", padx=8, pady=6)
        Label(img_card, text="Image Controls", font=("Segoe UI", 12, "bold"), fg="#e5e7eb", bg="#0b1220").pack(anchor="w", padx=8, pady=6)
        ib = Frame(img_card, bg="#0b1220")
        ib.pack(padx=8, pady=(0,8))
        self.select_img_btn = Button(ib, text="Select Image", font=("Segoe UI", 11), bg="#06b6d4", fg="white", command=self.select_image, width=12)
        self.select_img_btn.grid(row=0, column=0, padx=6, pady=4)
        self.run_img_btn = Button(ib, text="Run Detection", font=("Segoe UI", 11), bg="#0f1724", fg="white", command=self.run_detection, width=12)
        self.run_img_btn.grid(row=0, column=1, padx=6, pady=4)
        self.quit_btn = Button(ib, text="Quit", font=("Segoe UI", 11), bg="#ef4444", fg="white", command=self.root.quit, width=12)
        self.quit_btn.grid(row=0, column=2, padx=6, pady=4)

        # Video controls card
        vcard = Frame(ctrl_col, bg="#0b1220", bd=1, relief="groove")
        vcard.pack(fill="x", padx=8, pady=6)
        Label(vcard, text="Video Controls", font=("Segoe UI", 12, "bold"), fg="#e5e7eb", bg="#0b1220").pack(anchor="w", padx=8, pady=6)
        vbtns = Frame(vcard, bg="#0b1220")
        vbtns.pack(padx=8, pady=(0,8))
        self.select_video_btn = Button(vbtns, text="Select Video", font=("Segoe UI", 11), bg="#06b6d4", fg="white", command=self.select_video, width=12)
        self.select_video_btn.grid(row=0, column=0, padx=6, pady=4)
        self.toggle_video_btn = Button(vbtns, text="Start Video", font=("Segoe UI", 11), bg="#0f1724", fg="white", command=self.toggle_video, width=12)
        self.toggle_video_btn.grid(row=0, column=1, padx=6, pady=4)
        self.stop_video_btn = Button(vbtns, text="Stop Video", font=("Segoe UI", 11), bg="#ef4444", fg="white", command=self.stop_video, width=12)
        self.stop_video_btn.grid(row=0, column=2, padx=6, pady=4)

        # Performance controls card
        perf_card = Frame(ctrl_col, bg="#0b1220", bd=1, relief="groove")
        perf_card.pack(fill="x", padx=8, pady=6)
        Label(perf_card, text="Performance", font=("Segoe UI", 12, "bold"), fg="#e5e7eb", bg="#0b1220").pack(anchor="w", padx=8, pady=6)
        pf = Frame(perf_card, bg="#0b1220")
        pf.pack(padx=8, pady=(0,8))
        Label(pf, text="Frame skip:", fg="#cbd5e1", bg="#0b1220").grid(row=0, column=0, sticky="w")
        self.skip_spin = tk.Spinbox(pf, from_=1, to=20, width=6)
        self.skip_spin.grid(row=0, column=1, padx=6, pady=4)
        Label(pf, text="Detect scale %:", fg="#cbd5e1", bg="#0b1220").grid(row=1, column=0, sticky="w")
        self.scale_spin = tk.Spinbox(pf, values=(25,50,75,100), width=6)
        self.scale_spin.delete(0, 'end')
        self.scale_spin.insert(0, '100')
        self.scale_spin.grid(row=1, column=1, padx=6, pady=4)

        # Tracker / advanced card
        track_card = Frame(ctrl_col, bg="#0b1220", bd=1, relief="groove")
        track_card.pack(fill="x", padx=8, pady=6)
        Label(track_card, text="Tracker", font=("Segoe UI", 12, "bold"), fg="#e5e7eb", bg="#0b1220").pack(anchor="w", padx=8, pady=6)
        tf = Frame(track_card, bg="#0b1220")
        tf.pack(padx=8, pady=(0,8))
        Label(tf, text="IoU threshold:", fg="#cbd5e1", bg="#0b1220").grid(row=0, column=0, sticky="w")
        self.iou_scale = tk.Scale(tf, from_=0.1, to=1.0, resolution=0.05, orient="horizontal", length=160)
        self.iou_scale.set(0.3)
        self.iou_scale.grid(row=0, column=1, padx=6)
        Label(tf, text="Max missed:", fg="#cbd5e1", bg="#0b1220").grid(row=1, column=0, sticky="w")
        self.max_missed_spin = tk.Spinbox(tf, from_=1, to=300, width=6)
        self.max_missed_spin.delete(0, 'end')
        self.max_missed_spin.insert(0, '30')
        self.max_missed_spin.grid(row=1, column=1, padx=6, pady=4)
        self.show_boxes = tk.BooleanVar(value=True)
        cb = tk.Checkbutton(track_card, text="Show boxes", variable=self.show_boxes, bg="#0b1220", fg="#cbd5e1", selectcolor="#0b1220")
        cb.pack(anchor="w", padx=10, pady=(0,8))

        # Actions card
        action_card = Frame(ctrl_col, bg="#0b1220", bd=1, relief="groove")
        action_card.pack(fill="x", padx=8, pady=6)
        Label(action_card, text="Actions", font=("Segoe UI", 12, "bold"), fg="#e5e7eb", bg="#0b1220").pack(anchor="w", padx=8, pady=6)
        ab = Frame(action_card, bg="#0b1220")
        ab.pack(padx=8, pady=(0,8))
        self.save_btn = Button(ab, text="Save Summary", bg="#06b6d4", fg="white", command=self.save_summary, width=12)
        self.save_btn.grid(row=0, column=0, padx=6, pady=4)
        self.clear_btn = Button(ab, text="Clear Counts", bg="#f97316", fg="white", command=self.clear_counts, width=12)
        self.clear_btn.grid(row=0, column=1, padx=6, pady=4)
        self.clear_input_btn = Button(ab, text="Clear Input", bg="#374151", fg="white", command=self.clear_input, width=12)
        self.clear_input_btn.grid(row=0, column=2, padx=6, pady=4)

        # Bottom summary
        summary_strip = Frame(left_col, bg="#0b1220", height=80)
        summary_strip.pack(fill="x", pady=(6,0))
        self.summary_label = Label(summary_strip, text="No image selected.", font=("Segoe UI", 12), fg="#e5e7eb", bg="#0b1220", justify="left", anchor="w")
        self.summary_label.pack(side="left", padx=12)

        # video state
        self.video_path = None
        self.cap = None
        self.video_thread = None
        self.video_running = False
        self.last_detect_time = None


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

    def set_preset(self, name):
        # simple presets
        if name == 'accuracy':
            self.skip_spin.delete(0, 'end'); self.skip_spin.insert(0, '1')
            self.scale_spin.delete(0, 'end'); self.scale_spin.insert(0, '100')
            self.iou_scale.set(0.5)
            self.max_missed_spin.delete(0, 'end'); self.max_missed_spin.insert(0, '60')
        elif name == 'balanced':
            self.skip_spin.delete(0, 'end'); self.skip_spin.insert(0, '2')
            self.scale_spin.delete(0, 'end'); self.scale_spin.insert(0, '75')
            self.iou_scale.set(0.35)
            self.max_missed_spin.delete(0, 'end'); self.max_missed_spin.insert(0, '30')
        else:  # fast
            self.skip_spin.delete(0, 'end'); self.skip_spin.insert(0, '4')
            self.scale_spin.delete(0, 'end'); self.scale_spin.insert(0, '50')
            self.iou_scale.set(0.25)
            self.max_missed_spin.delete(0, 'end'); self.max_missed_spin.insert(0, '15')

    def save_summary(self):
        # write aggregated counts to a timestamped txt file
        try:
            unique = self.tracker.get_unique_counts() if hasattr(self, 'tracker') else {}
        except Exception:
            unique = {}
        fname = filedialog.asksaveasfilename(defaultextension='.txt', filetypes=[('Text','*.txt')], initialfile='summary.txt')
        if not fname:
            return
        with open(fname, 'w') as f:
            f.write('Aggregated unique counts\n')
            for k, v in unique.items():
                f.write(f"{k}: {v}\n")
        self.summary_label.config(text=f"Saved summary to {os.path.basename(fname)}")

    def clear_counts(self):
        # reset tracker and UI aggregated counts
        if hasattr(self, 'tracker'):
            self.tracker = SimpleTracker(iou_threshold=float(self.iou_scale.get()), max_missed=int(self.max_missed_spin.get()))
        self.agg_label.config(text='Aggregated: -')
        self.summary_label.config(text='Counts cleared')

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

    def select_video(self):
        path = filedialog.askopenfilename(filetypes=[("Video files", "*.mp4 *.avi *.mov *.mkv")])
        if path:
            self.video_path = path
            self.summary_label.config(text="Selected video: " + os.path.basename(path))

    def clear_input(self):
        """Clear image/video previews and stop any running video."""
        # stop video if running
        if self.video_running:
            self.video_running = False
            # toggle button text back on main thread
            try:
                self.root.after(0, lambda: self.toggle_video_btn.config(text="Start Video"))
            except Exception:
                pass
        # release capture
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None
        # clear selected paths
        self.video_path = None
        self.selected_image_path = None
        self.output_image_path = None
        # clear image widgets
        try:
            self.img_label.config(image='')
            self.img_label.image = None
            self.out_label.config(image='')
            self.out_label.image = None
        except Exception:
            pass
        # reset labels
        self.summary_label.config(text="No image selected.")
        self.agg_label.config(text='Aggregated: -')

    def toggle_video(self):
        if not self.video_path:
            messagebox.showwarning("No Video", "Please select a video first.")
            return
        if self.video_running:
            # stop
            self.video_running = False
            self.toggle_video_btn.config(text="Start Video")
        else:
            # start
            self.video_running = True
            self.toggle_video_btn.config(text="Pause Video")
            # initialize tracker with UI params
            try:
                iou_t = float(self.iou_scale.get())
            except Exception:
                iou_t = 0.3
            try:
                mm = int(self.max_missed_spin.get())
            except Exception:
                mm = 30
            self.tracker = SimpleTracker(iou_threshold=iou_t, max_missed=mm)
            # reset any previous cap
            if self.cap is not None:
                try:
                    self.cap.release()
                except Exception:
                    pass
            self.video_thread = threading.Thread(target=self.video_loop, daemon=True)
            self.video_thread.start()

    def stop_video(self):
        if self.video_running:
            self.video_running = False
        if self.cap is not None:
            try:
                self.cap.release()
            except Exception:
                pass
        self.summary_label.config(text="Video stopped.")

    def video_loop(self):
        # Open capture
        self.cap = cv2.VideoCapture(self.video_path)
        if not self.cap.isOpened():
            self.root.after(0, lambda: self.summary_label.config(text="Failed to open video."))
            self.video_running = False
            return
        fps = self.cap.get(cv2.CAP_PROP_FPS) or 25
        delay = 1.0 / fps
        frame_idx = 0
        last_img_tk = None
        while self.video_running and self.cap.isOpened():
            ret, frame = self.cap.read()
            if not ret:
                break
            # performance options
            try:
                skip = int(self.skip_spin.get())
            except Exception:
                skip = 1
            try:
                scale_percent = int(self.scale_spin.get())
            except Exception:
                scale_percent = 100
            scale = max(1, scale_percent) / 100.0

            process_frame = (frame_idx % skip == 0)
            counts = {"car": 0, "bus": 0, "truck": 0, "bike": 0}
            if process_frame:
                # resize for detection to speed up
                if scale != 1.0:
                    small = cv2.resize(frame, (0,0), fx=scale, fy=scale)
                else:
                    small = frame
                try:
                    result = tfnet.return_predict(small)
                except Exception as e:
                    print("Detection error:", e)
                    result = []
                detections = []
                h_small, w_small = small.shape[:2]
                h, w = frame.shape[:2]
                scale_x = w / float(w_small)
                scale_y = h / float(h_small)
                for vehicle in result:
                    label = vehicle.get('label')
                    if label == 'car':
                        counts['car'] += 1
                    elif label == 'bus':
                        counts['bus'] += 1
                    elif label == 'truck':
                        counts['truck'] += 1
                    elif label in ['bicycle', 'motorbike']:
                        counts['bike'] += 1
                    else:
                        continue
                    tl = vehicle['topleft']
                    br = vehicle['bottomright']
                    # scale coords back to original frame size
                    x1 = int(tl['x'] * scale_x)
                    y1 = int(tl['y'] * scale_y)
                    x2 = int(br['x'] * scale_x)
                    y2 = int(br['y'] * scale_y)
                    detections.append((x1, y1, x2, y2, label))
                # update tracker and get active tracks
                tracks = self.tracker.update(detections)
                # draw detections and track ids (if enabled)
                for tid, bbox, tlabel in tracks:
                    x1, y1, x2, y2 = bbox
                    if self.show_boxes.get():
                        frame = cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0,255,0), 2)
                        frame = cv2.putText(frame, f"{tlabel}-{tid}", (int(x1), int(y1)-6), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0,0,0), 1)
                # update active tracks label
                try:
                    self.root.after(0, lambda n=len(tracks): self.active_tracks_label.config(text=f"Active: {n}"))
                except Exception:
                    pass
            else:
                # if not processing this frame, show previous annotated image if available
                if last_img_tk is not None:
                    def upd_prev():
                        self.out_label.config(image=last_img_tk)
                        self.out_label.image = last_img_tk
                    self.root.after(0, upd_prev)
                    frame_idx += 1
                    time.sleep(min(delay, 0.04))
                    continue
            # Convert and display
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img_pil = Image.fromarray(frame_rgb)
            img_pil.thumbnail((500, 350))
            img_tk = ImageTk.PhotoImage(img_pil)
            # update GUI on main thread
            def update_gui():
                self.out_label.config(image=img_tk)
                self.out_label.image = img_tk
                s = "Frame counts - "
                s += ", ".join([f"{k.title()}: {v}" for k, v in counts.items()])
                self.summary_label.config(text=s)
            # measure FPS (rough)
            now = time.time()
            if self.last_detect_time is None:
                self.last_detect_time = now
            dt = now - self.last_detect_time
            if dt > 0:
                fps = 1.0 / dt
            else:
                fps = 0.0
            self.last_detect_time = now
            try:
                self.root.after(0, lambda f=fps: self.fps_label.config(text=f"FPS: {f:.1f}"))
            except Exception:
                pass
            self.root.after(0, update_gui)
            last_img_tk = img_tk
            frame_idx += 1
            time.sleep(min(delay, 0.04))
        # cleanup
        try:
            self.cap.release()
        except Exception:
            pass
        self.video_running = False
        # show aggregated unique counts
        try:
            unique = self.tracker.get_unique_counts()
        except Exception:
            unique = {}
        if unique:
            agg = "Aggregated unique counts: \n"
            for k, v in unique.items():
                agg += f"{k.title()}: {v}\n"
        else:
            agg = "No tracked objects."
        # update both summary_label and agg_label
        def upd_agg():
            self.summary_label.config(text=agg)
            self.agg_label.config(text=('Aggregated: ' + ', '.join([f"{k.title()}:{v}" for k, v in unique.items()]) ) if unique else 'Aggregated: -')
        self.root.after(0, upd_agg)
        self.root.after(0, lambda: self.toggle_video_btn.config(text="Start Video"))

    # count_vehicles is no longer needed since detectVehicles returns actual counts


if __name__ == "__main__":
    root = tk.Tk()
    app = VehicleDetectionApp(root)
    root.mainloop()