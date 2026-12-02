
import cv2
import os

def analyze_video(video_path):
    if not os.path.isfile(video_path):
        print("ERROR: Video file not found!")
        return

    video = cv2.VideoCapture(video_path)

    if not video.isOpened():
        print("ERROR: Could not open this video!")
        return

    fps = video.get(cv2.CAP_PROP_FPS)
    total_frames = video.get(cv2.CAP_PROP_FRAME_COUNT)
    duration = total_frames / fps if fps > 0 else 0

    print("\n===== VIDEO INFORMATION =====")
    print(f"Duration: {duration:.2f} seconds")
    print(f"FPS: {fps:.2f}")
    print(f"Total frames: {int(total_frames)}")

    output_folder = "Shorts_Output/frames"
    os.makedirs(output_folder, exist_ok=True)

    print("\n===== EXTRACTING FRAMES =====")

    for second in range(0, int(duration) + 1, 5):
        video.set(cv2.CAP_PROP_POS_MSEC, second * 1000)
        success, frame = video.read()

        if success:
            filename = f"frame_{second}s.jpg"
            filepath = os.path.join(output_folder, filename)
            cv2.imwrite(filepath, frame)
            print(f"Saved: {filepath}")

    video.release()
    print("\nVideo analysis completed successfully!")

if __name__ == "__main__":
    video_path = input("\nEnter the full path of your MP4 video: ").strip().strip('"')
    analyze_video(video_path)
