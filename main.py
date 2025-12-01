import cv2
import easyocr
import numpy as np
import os
import time
from datetime import datetime

from database import init_db, save_entry
from detector import detect_license_plate


# אתחול הקורא של EasyOCR (טוען את המודל לזיכרון - קורה רק פעם אחת בהתחלה)
# אנו משתמשים באנגלית ('en') כי מספרים נכללים שם.
print("Loading AI model... please wait...")
reader = easyocr.Reader(["en"], gpu=False)
print("Model loaded!")

# טעינת המזהה של לוחיות רישוי (מובנה בתוך OpenCV)
plate_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades + "haarcascade_russian_plate_number.xml"
)

if plate_cascade.empty():
    raise IOError("Failed to load haarcascade_russian_plate_number.xml")

def main():
    # Initialize database (creates the file/table if needed)
    init_db()

    cap = cv2.VideoCapture(0)

    if not cap.isOpened():
        print("Error: Could not open video stream.")
        return

    print("System started. Point camera at a license plate.")
    print("Press 'q' to quit.")

    # נשמור את מספר הרכב האחרון שנשמר והזמן שבו נשמר
    last_saved_plate = ""
    last_saved_time = 0

    # דילי ארוך יותר בין שמירה לשמירה (בשניות)
    # אפשר לשנות את המספר הזה לפי הצורך (למשל 30, 60, 120)
    COOLDOWN_SECONDS = 60

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Warning: failed to read frame from camera")
            continue

        # שליחה לזיהוי דרך המודול detector (מעביר reader ו‑plate_cascade)
        processed_frame, text = detect_license_plate(frame, reader, plate_cascade)

        if text:
            # ננקה את הטקסט מרווחים ותווים מיותרים כדי לזהות כפילויות בצורה טובה יותר
            normalized_text = "".join(c for c in text.upper() if c.isalnum())

            if normalized_text:
                current_time = time.time()

                is_same_plate = normalized_text == last_saved_plate
                is_within_cooldown = current_time - last_saved_time < COOLDOWN_SECONDS

                if is_same_plate and is_within_cooldown:
                    # מדלגים - אותו מספר רכב נשמר לאחרונה, לא רוצים כפילויות
                    pass
                else:
                    if len(normalized_text) > 5:
                        print(f"Detected: {normalized_text}")

                        # שמירת התמונה והכנסת הרשומה לבסיס הנתונים
                        os.makedirs("captured_images", exist_ok=True)
                        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
                        safe_plate = "".join(
                            c for c in normalized_text if c.isalnum() or c in ("-", "_")
                        )
                        filename = (
                            f"{safe_plate}_{timestamp_str}.jpg"
                            if safe_plate
                            else f"plate_{timestamp_str}.jpg"
                        )
                        image_path = os.path.join("captured_images", filename)

                        # שומר את הפריים הנוכחי (עם המסגרת) לקובץ
                        cv2.imwrite(image_path, processed_frame)

                        # שומר את הפרטים בבסיס הנתונים
                        save_entry(normalized_text, image_path)

                        last_saved_plate = normalized_text
                        last_saved_time = current_time

        cv2.imshow('Smart Parking System', processed_frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()