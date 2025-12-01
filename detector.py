"""
detector.py

מודול שמרכז את לוגיקת זיהוי לוחיות הרישוי בעזרת OpenCV + EasyOCR.
משתמשים בו מ־main.py על ידי ייבוא פונקציה אחת עיקרית:

from detector import detect_license_plate

processed_frame, text = detect_license_plate(frame, reader, plate_cascade)
"""

import cv2
import numpy as np


def preprocess_plate(roi_gray: np.ndarray) -> np.ndarray:
    """
    עיבוד מוקדם לאזור לוחית הרישוי (ROI) כדי לשפר את תוצאות ה‑OCR.

    :param roi_gray: תמונת ROI בגווני אפור של אזור לוחית הרישוי.
    :return: תמונת ROI שעברה סינון וריבוי ניגודיות (מתאימה יותר ל‑OCR).
    """
    # סינון רעשים תוך שמירה על קצוות
    roi = cv2.bilateralFilter(roi_gray, 11, 17, 17)

    # העלאת ניגודיות עם סף אדפטיבי
    roi = cv2.adaptiveThreshold(
        roi,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        11,
        2,
    )
    return roi


def detect_license_plate(frame, reader, plate_cascade):
    """
    מאתר לוחיות רישוי בפריים, מסמן אותן ומחזיר גם טקסט מזוהה (אם נמצא).

    :param frame: תמונה בצבע (BGR) כפי שנקלטה מהמצלמה.
    :param reader: מופע של easyocr.Reader מאותחל ב-main.py
    :param plate_cascade: אובייקט CascadeClassifier מאותחל ב-main.py
    :return: tuple (processed_frame, detected_text)
             processed_frame - הפריים עם מלבנים וטקסט מצוירים עליו.
             detected_text   - טקסט מספר הרכב אם זוהה, אחרת מחרוזת ריקה.
    """
    # המרת התמונה לגווני אפור (משפר את מהירות הזיהוי)
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

    # חיפוש לוחיות בתמונה
    plates = plate_cascade.detectMultiScale(gray, 1.1, 4)

    if len(plates) == 0:
        # אם לא נמצאו לוחיות – נחזיר את הפריים המקורי בלי טקסט
        return frame, ""

    detected_text = ""

    for (x, y, w, h) in plates:
        # ציור ריבוע סביב הלוחית שזוהתה
        cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 0, 0), 2)

        # חיתוך האזור של הלוחית בלבד (Region of Interest)
        roi_gray = gray[y : y + h, x : x + w]

        # עיבוד מוקדם ללוחית
        roi_processed = preprocess_plate(roi_gray)

        # ניתן לפתוח חלון דיבאג לראות מה ה‑OCR מקבל, אם רוצים:
        # cv2.imshow("Plate ROI", roi_processed)

        # זיהוי טקסט בתוך הריבוע (OCR)
        # detail=0 מחזיר רק את הטקסט בלי מיקום ורמת ביטחון
        try:
            results = reader.readtext(
                roi_processed,
                detail=0,
                allowlist="0123456789",
            )

            if results:
                detected_text = results[0]  # לוקח את התוצאה הראשונה

                # כתיבת הטקסט מעל הריבוע
                cv2.putText(
                    frame,
                    detected_text,
                    (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.9,
                    (36, 255, 12),
                    2,
                )

        except Exception as e:
            print(f"[detector.py] OCR error: {e}")

    # נחזיר את הפריים לאחר הסימון ואת הטקסט האחרון שזוהה (אם בכלל)
    return frame, detected_text
