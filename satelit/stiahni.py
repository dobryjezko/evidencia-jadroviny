import io, requests
from PIL import Image
Z, X0, X1, Y0, Y1 = 17, 71827, 71836, 45519, 45529
U = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
img = Image.new("RGB", ((X1-X0+1)*256, (Y1-Y0+1)*256))
s = requests.Session(); s.headers["User-Agent"] = "slovberry-palantir"
for x in range(X0, X1+1):
    for y in range(Y0, Y1+1):
        r = s.get(U.format(z=Z, x=x, y=y), timeout=30); r.raise_for_status()
        img.paste(Image.open(io.BytesIO(r.content)).convert("RGB"), ((x-X0)*256, (y-Y0)*256))
img.save("satelit/sat.jpg", quality=80, optimize=True)
print(img.size)
