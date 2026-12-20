from PIL import Image
from pathlib import Path

pasta = Path(__file__).parent
imagem = Image.open(pasta / "aaaaaeae.jpg")

imagem.save(
    pasta / "aaaaaeae.ico",
    format="ICO",
    sizes=[(256, 256), (128, 128), (64, 64), (32, 32), (16, 16)]
)
