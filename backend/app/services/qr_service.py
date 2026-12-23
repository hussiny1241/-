from io import BytesIO

import qrcode


def generate_album_qr_bytes(url: str) -> bytes:
    qr = qrcode.QRCode(version=None, box_size=10, border=4)
    qr.add_data(url)
    qr.make(fit=True)
    image = qr.make_image(fill_color="#0a192f", back_color="white")
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
