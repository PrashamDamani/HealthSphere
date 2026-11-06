"""
HealthSphere 2.0 - OCR Service
Tesseract-based OCR for document and lab report text extraction.
"""
import asyncio
import io
import os
from pathlib import Path
from typing import Optional, Dict, Any, List, Tuple
from dataclasses import dataclass
import structlog

from app.core.config import get_settings

settings = get_settings()
logger = structlog.get_logger(__name__)


@dataclass
class OCRResult:
    """Result of OCR processing."""
    text: str
    confidence: float
    language: str
    page_count: int
    extracted_data: Dict[str, Any]


class OCRService:
    """OCR service using Tesseract for text extraction from images and PDFs."""

    def __init__(self):
        self.enabled = settings.OCR_ENABLED
        self.tesseract_cmd = settings.TESSERACT_CMD
        self.default_language = settings.OCR_LANGUAGE
        self.dpi = settings.OCR_DPI
        self._tesseract_available = False

        if self.enabled:
            self._check_tesseract()

    def _check_tesseract(self):
        """Check if Tesseract is available."""
        try:
            import pytesseract
            if self.tesseract_cmd:
                pytesseract.pytesseract.tesseract_cmd = self.tesseract_cmd

            # Test tesseract
            version = pytesseract.get_tesseract_version()
            self._tesseract_available = True
            logger.info("Tesseract OCR available", version=str(version))
        except Exception as e:
            logger.warning("Tesseract not available, OCR will be disabled", error=str(e))
            self._tesseract_available = False
            self.enabled = False

    async def process_image(
        self,
        image_path: str,
        language: Optional[str] = None,
        dpi: Optional[int] = None,
    ) -> OCRResult:
        """Process a single image file with OCR."""
        if not self.enabled or not self._tesseract_available:
            return OCRResult(
                text="",
                confidence=0.0,
                language=language or self.default_language,
                page_count=1,
                extracted_data={"error": "OCR not available"},
            )

        try:
            import pytesseract
            from PIL import Image

            loop = asyncio.get_event_loop()

            def _process():
                # Open and preprocess image
                img = Image.open(image_path)

                # Convert to RGB if needed
                if img.mode != "RGB":
                    img = img.convert("RGB")

                # Set DPI if specified
                if dpi:
                    img.save(image_path, dpi=(dpi, dpi))

                # Run OCR
                lang = language or self.default_language
                custom_config = f"--oem 3 --psm 6 -l {lang}"

                # Get detailed data
                data = pytesseract.image_to_data(img, config=custom_config, output_type=pytesseract.Output.DICT)

                # Extract text
                text = pytesseract.image_to_string(img, config=custom_config)

                # Calculate average confidence
                confidences = [int(c) for c in data["conf"] if int(c) > 0]
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0

                return {
                    "text": text.strip(),
                    "confidence": avg_confidence / 100.0,
                    "language": lang,
                    "page_count": 1,
                    "data": data,
                }

            result = await loop.run_in_executor(None, _process)

            # Extract structured data
            extracted_data = self._extract_structured_data(result["text"], result.get("data"))

            return OCRResult(
                text=result["text"],
                confidence=result["confidence"],
                language=result["language"],
                page_count=result["page_count"],
                extracted_data=extracted_data,
            )

        except Exception as e:
            logger.error("OCR processing failed", image_path=image_path, error=str(e), exc_info=True)
            return OCRResult(
                text="",
                confidence=0.0,
                language=language or self.default_language,
                page_count=1,
                extracted_data={"error": str(e)},
            )

    async def process_pdf(
        self,
        pdf_path: str,
        language: Optional[str] = None,
        dpi: Optional[int] = None,
    ) -> OCRResult:
        """Process a PDF file with OCR (page by page)."""
        if not self.enabled or not self._tesseract_available:
            return OCRResult(
                text="",
                confidence=0.0,
                language=language or self.default_language,
                page_count=0,
                extracted_data={"error": "OCR not available"},
            )

        try:
            from pdf2image import convert_from_path
            import pytesseract

            loop = asyncio.get_event_loop()

            def _process():
                # Convert PDF to images
                images = convert_from_path(
                    pdf_path,
                    dpi=dpi or self.dpi,
                    thread_count=2,
                )

                all_text = []
                all_confidences = []
                total_pages = len(images)

                lang = language or self.default_language
                custom_config = f"--oem 3 --psm 6 -l {lang}"

                for i, img in enumerate(images):
                    # Convert to RGB
                    if img.mode != "RGB":
                        img = img.convert("RGB")

                    # Get OCR data
                    data = pytesseract.image_to_data(img, config=custom_config, output_type=pytesseract.Output.DICT)
                    text = pytesseract.image_to_string(img, config=custom_config)

                    all_text.append(f"--- Page {i+1} ---\n{text.strip()}")

                    confidences = [int(c) for c in data["conf"] if int(c) > 0]
                    if confidences:
                        all_confidences.extend(confidences)

                full_text = "\n\n".join(all_text)
                avg_confidence = sum(all_confidences) / len(all_confidences) if all_confidences else 0

                return {
                    "text": full_text,
                    "confidence": avg_confidence / 100.0,
                    "language": lang,
                    "page_count": total_pages,
                }

            result = await loop.run_in_executor(None, _process)

            extracted_data = self._extract_structured_data(result["text"])

            return OCRResult(
                text=result["text"],
                confidence=result["confidence"],
                language=result["language"],
                page_count=result["page_count"],
                extracted_data=extracted_data,
            )

        except Exception as e:
            logger.error("PDF OCR processing failed", pdf_path=pdf_path, error=str(e), exc_info=True)
            return OCRResult(
                text="",
                confidence=0.0,
                language=language or self.default_language,
                page_count=0,
                extracted_data={"error": str(e)},
            )

    async def process_file(
        self,
        file_path: str,
        language: Optional[str] = None,
        dpi: Optional[int] = None,
    ) -> OCRResult:
        """Process any supported file (image or PDF) with OCR."""
        path = Path(file_path)
        suffix = path.suffix.lower()

        if suffix in [".pdf"]:
            return await self.process_pdf(file_path, language, dpi)
        elif suffix in [".jpg", ".jpeg", ".png", ".tiff", ".tif", ".bmp", ".webp"]:
            return await self.process_image(file_path, language, dpi)
        else:
            return OCRResult(
                text="",
                confidence=0.0,
                language=language or self.default_language,
                page_count=0,
                extracted_data={"error": f"Unsupported file type: {suffix}"},
            )

    def _extract_structured_data(self, text: str, tesseract_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Extract structured medical data from OCR text."""
        import re

        extracted = {
            "patient_name": None,
            "dates": [],
            "medications": [],
            "lab_values": [],
            "vital_signs": {},
            "diagnoses": [],
            "phone_numbers": [],
            "emails": [],
        }

        # Extract dates
        date_patterns = [
            r'\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b',
            r'\b\d{4}[/-]\d{1,2}[/-]\d{1,2}\b',
            r'\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}\b',
        ]
        for pattern in date_patterns:
            extracted["dates"].extend(re.findall(pattern, text, re.IGNORECASE))

        # Extract phone numbers
        phone_pattern = r'(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}'
        extracted["phone_numbers"] = re.findall(phone_pattern, text)

        # Extract emails
        email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
        extracted["emails"] = re.findall(email_pattern, text)

        # Extract lab values (common patterns)
        lab_patterns = [
            r'(?:WBC|RBC|HGB|HCT|MCV|MCH|MCHC|PLT|MPV|RDW|NEUT|LYMPH|MONO|EOS|BASO)\s*[:=]?\s*(\d+\.?\d*)',
            r'(?:Glucose|Cholesterol|HDL|LDL|Triglycerides|HbA1c|Creatinine|BUN|GFR|eGFR)\s*[:=]?\s*(\d+\.?\d*)',
            r'(?:TSH|T3|T4|Free T3|Free T4)\s*[:=]?\s*(\d+\.?\d*)',
            r'(?:Vitamin D|B12|Folate|Iron|Ferritin)\s*[:=]?\s*(\d+\.?\d*)',
        ]
        for pattern in lab_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                extracted["lab_values"].append({"test": pattern.split("|")[0], "value": match})

        # Extract vital signs
        vital_patterns = {
            "blood_pressure": r'(?:BP|Blood Pressure)\s*[:=]?\s*(\d{2,3}/\d{2,3})',
            "heart_rate": r'(?:HR|Heart Rate|Pulse)\s*[:=]?\s*(\d{2,3})',
            "temperature": r'(?:Temp|Temperature)\s*[:=]?\s*(\d{2,3}\.?\d*)',
            "respiratory_rate": r'(?:RR|Respiratory Rate)\s*[:=]?\s*(\d{1,2})',
            "oxygen_saturation": r'(?:SpO2|O2 Sat|Oxygen)\s*[:=]?\s*(\d{2,3})',
            "weight": r'(?:Weight|Wt)\s*[:=]?\s*(\d{2,3}\.?\d*)\s*(?:kg|lb|kg)',
            "height": r'(?:Height|Ht)\s*[:=]?\s*(\d{2,3}\.?\d*)\s*(?:cm|in)',
        }
        for vital, pattern in vital_patterns.items():
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                extracted["vital_signs"][vital] = match.group(1)

        # Extract medication names (basic pattern)
        med_pattern = r'\b(?:Take|Rx|Prescribed|Medication|Drug)\s*:?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)'
        med_matches = re.findall(med_pattern, text)
        extracted["medications"] = list(set(med_matches))

        # Extract patient name (look for "Patient:" or "Name:" patterns)
        name_patterns = [
            r'(?:Patient|Name)\s*[:=]\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
            r'(?:Mr|Mrs|Ms|Dr)\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)',
        ]
        for pattern in name_patterns:
            match = re.search(pattern, text)
            if match:
                extracted["patient_name"] = match.group(1).strip()
                break

        return extracted

    async def extract_lab_parameters(self, text: str) -> List[Dict[str, Any]]:
        """Extract structured lab parameters from OCR text."""
        import re

        parameters = []

        # Common lab test patterns with units and reference ranges
        lab_patterns = [
            # CBC
            (r'(WBC|White Blood Cell)\s*[:=]?\s*(\d+\.?\d*)\s*(?:K/uL|K/µL|x10\^3/uL|10\^3/µL)', "K/uL", 4.5, 11.0),
            (r'(RBC|Red Blood Cell)\s*[:=]?\s*(\d+\.?\d*)\s*(?:M/uL|M/µL|x10\^6/uL)', "M/uL", 4.5, 5.9),
            (r'(HGB|Hemoglobin|Hgb)\s*[:=]?\s*(\d+\.?\d*)\s*(?:g/dL|g/L)', "g/dL", 12.0, 16.0),
            (r'(HCT|Hematocrit)\s*[:=]?\s*(\d+\.?\d*)\s*%', "%", 36.0, 48.0),
            (r'(MCV)\s*[:=]?\s*(\d+\.?\d*)\s*fL', "fL", 80.0, 100.0),
            (r'(MCH)\s*[:=]?\s*(\d+\.?\d*)\s*pg', "pg", 27.0, 33.0),
            (r'(MCHC)\s*[:=]?\s*(\d+\.?\d*)\s*g/dL', "g/dL", 32.0, 36.0),
            (r'(PLT|Platelet)\s*[:=]?\s*(\d+\.?\d*)\s*(?:K/uL|K/µL|x10\^3/uL)', "K/uL", 150.0, 450.0),

            # Metabolic
            (r'(Glucose|Blood Sugar)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 70.0, 100.0),
            (r'(HbA1c|A1c)\s*[:=]?\s*(\d+\.?\d*)\s*%', "%", 4.0, 5.6),
            (r'(Creatinine)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 0.6, 1.3),
            (r'(BUN|Blood Urea Nitrogen)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 7.0, 20.0),
            (r'(eGFR|GFR)\s*[:=]?\s*(\d+\.?\d*)\s*mL/min', "mL/min", 90.0, 120.0),

            # Lipid
            (r'(Cholesterol|Total Cholesterol)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 0.0, 200.0),
            (r'(HDL)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 40.0, 60.0),
            (r'(LDL)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 0.0, 100.0),
            (r'(Triglycerides|Trig)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 0.0, 150.0),

            # Thyroid
            (r'(TSH)\s*[:=]?\s*(\d+\.?\d*)\s*mIU/L', "mIU/L", 0.4, 4.0),
            (r'(T3|Triiodothyronine)\s*[:=]?\s*(\d+\.?\d*)\s*ng/dL', "ng/dL", 80.0, 200.0),
            (r'(T4|Thyroxine)\s*[:=]?\s*(\d+\.?\d*)\s*µg/dL', "µg/dL", 5.0, 12.0),

            # Vitamins
            (r'(Vitamin D|25-OH Vitamin D)\s*[:=]?\s*(\d+\.?\d*)\s*ng/mL', "ng/mL", 30.0, 100.0),
            (r'(Vitamin B12|B12)\s*[:=]?\s*(\d+\.?\d*)\s*pg/mL', "pg/mL", 200.0, 900.0),
            (r'(Folate|Folic Acid)\s*[:=]?\s*(\d+\.?\d*)\s*ng/mL', "ng/mL", 3.0, 20.0),
            (r'(Iron)\s*[:=]?\s*(\d+\.?\d*)\s*µg/dL', "µg/dL", 60.0, 170.0),
            (r'(Ferritin)\s*[:=]?\s*(\d+\.?\d*)\s*ng/mL', "ng/mL", 12.0, 300.0),

            # Liver
            (r'(ALT|SGPT)\s*[:=]?\s*(\d+\.?\d*)\s*U/L', "U/L", 7.0, 56.0),
            (r'(AST|SGOT)\s*[:=]?\s*(\d+\.?\d*)\s*U/L', "U/L", 10.0, 40.0),
            (r'(ALP)\s*[:=]?\s*(\d+\.?\d*)\s*U/L', "U/L", 44.0, 147.0),
            (r'(Bilirubin|Total Bilirubin)\s*[:=]?\s*(\d+\.?\d*)\s*mg/dL', "mg/dL", 0.1, 1.2),
        ]

        for pattern, unit, ref_low, ref_high in lab_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    test_name = match[0]
                    value_str = match[1]
                else:
                    test_name = pattern.split("|")[0].strip("()")
                    value_str = match

                try:
                    value = float(value_str)
                    # Determine if abnormal
                    is_abnormal = value < ref_low or value > ref_high
                    status = "low" if value < ref_low else "high" if value > ref_high else "normal"

                    parameters.append({
                        "name": test_name,
                        "value": value,
                        "unit": unit,
                        "reference_low": ref_low,
                        "reference_high": ref_high,
                        "status": status,
                        "is_abnormal": is_abnormal,
                    })
                except ValueError:
                    continue

        return parameters


# Global OCR service instance
ocr_service = OCRService()