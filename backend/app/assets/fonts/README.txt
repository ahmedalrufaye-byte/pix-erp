ضع هنا ملف الخط `Tajawal-Regular.ttf` (نفس الخط المستخدم في تطبيق Flutter) لضمان
ظهور النصوص العربية بشكل صحيح داخل تقارير PDF.

يمكن تحميله مجانًا من Google Fonts:
https://fonts.google.com/specimen/Tajawal

بعد التحميل، انسخ الملف إلى:
backend/app/assets/fonts/Tajawal-Regular.ttf

إن لم يوجد الملف، ستعمل التقارير لكن بخط بديل لا يدعم العربية بشكل كامل
(راجع app/services/pdf_report_service.py - fallback إلى Helvetica).
