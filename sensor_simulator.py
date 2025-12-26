import random
import time

def get_sensor_data():
    """
    Alarm çok sık olmasın diye çoğu veri normal aralıkta.
    """

    # SICAKLIK
    if random.random() < 0.07:  # %7 ihtimal kriz
        temperature = round(random.uniform(70, 90), 1)
    else:
        temperature = round(random.uniform(20, 60), 1)

    # SU SEVİYESİ
    if random.random() < 0.06:  # %6 düşük seviye
        water_level = random.randint(5, 20)
    else:
        water_level = random.randint(40, 100)

    # DUMAN
    if random.random() < 0.08:  # %8 çok yüksek
        smoke_level = random.randint(80, 100)
    else:
        smoke_level = random.randint(0, 50)

    # KAPI
    door = random.choices(
        ["Kapalı", "Açık"],
        weights=[85, 15]
    )[0]

    return {
        "temperature": temperature,
        "water_level": water_level,
        "smoke_level": smoke_level,
        "door": door,
        "time": time.strftime("%H:%M:%S"),
    }
