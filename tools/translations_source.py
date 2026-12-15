"""Authoritative UI text. Generate distributable files with build_translations.py."""

def fields(keys, values):
    values = values.strip().splitlines()
    keys = keys.split()
    assert len(keys) == len(values), (keys, values)
    return dict(zip(keys, values, strict=True))

CARD_KEYS = "name invalid_entity waiting retry_connection connecting setting off_subtitle calm_subtitle turn_on turn_off brightness brightness_aria brightness_hint mood calm effect_aria tempo speed local automations service_error confirmation_timeout description"
DASHBOARD_KEYS = "title view_title tagline intro footer_title automations settings"
CONFIG_KEYS = "title description devices dashboard dashboard_name no_devices_selected no_devices_found device_not_found already_configured"
EFFECT_KEYS = "off combination waves sequential slow_glow chasing slow_fade twinkle steady"
BLUEPRINT_KEYS = "schedule_title schedule_description action_title action_description lights on_time off_time mode brightness brightness_description at operation on off set_brightness set_effect effect effect_description"

LOCALIZATIONS = {
    "en": {
        "config": fields(CONFIG_KEYS, """
Choose your lights
Select one or more light sets. To discover new sets, power them on and close the phone app. The dashboard is generated automatically; you can add your own views alongside it.
Light sets
Create a dashboard with custom controls
Dashboard name
Select at least one light set.
No lights found. Check Bluetooth, turn the lights on, then reopen this form.
The selected light is no longer listed. Reopen this form.
Already configured. Choose light sets in the integration options.
"""),
        "card": fields(CARD_KEYS, """
Christmas lights
Choose a light entity (entity: light.…)
Unavailable. Retrying automatically.
Retry connection
Connecting…
Setting the lights…
A quiet moment. Ready when you are.
Soft, steady light
Turn on
Turn off
Brightness
Brightness in percent
Changing brightness switches the lights to steady light.
Light mood
Calm
Choose a lighting effect
Tempo
Effect speed
BLUETOOTH · LOCAL
Automations
Could not change the settings. Please try again.
The brightness update was not confirmed. Showing the last known value.
Brightness, mood and tempo. Local Bluetooth light control.
"""),
        "dashboard": fields(DASHBOARD_KEYS, """
Lights
An evening in good light
Little lights. Big atmosphere.
Choose a mood for every light set.
Your lights, your rules
Create an automation from a template
Choose light sets
"""),
        "effects": dict(zip(EFFECT_KEYS.split(), ["Calm · brightness control", "Combination", "Waves", "Sequential", "Slow glow", "Chasing", "Slow fade", "Twinkle", "Steady"], strict=True)),
        "exceptions": {"control_failed": "Could not control {name}: {error}", "unknown_effect": "Unknown lighting effect: {effect}"},
        "blueprint": fields(BLUEPRINT_KEYS, """
Lights · evening schedule
Turn selected light sets on and off at the chosen times. Choose brightness control or a lighting effect. Selecting an effect switches the device to effect mode.
Lights · a change at a chosen time
Turn on, turn off, set brightness or select an effect at a chosen time. Create several automations for different times and choose one or more light sets for each.
Light sets
Turn-on time
Turn-off time
Light mood
Brightness
Used only in brightness mode; switches the lights to steady light.
Time of change
Action
Turn on
Turn off
Set brightness
Choose an effect
Lighting effect
Used for the choose-effect action.
"""),
    },
    "pl": {
        "config": fields(CONFIG_KEYS, """
Wybierz swoje lampki
Zaznacz jeden lub kilka zestawów. Aby znaleźć nowe lampki, włącz je i zamknij aplikację na telefonie. Dashboard jest generowany automatycznie; własne widoki możesz dodać obok niego.
Zestawy lampek
Utwórz dashboard z własnymi kartami sterowania
Nazwa dashboardu
Wybierz przynajmniej jeden zestaw.
Nie wykryto lampek. Sprawdź adapter Bluetooth, włącz lampki i ponownie otwórz ten formularz.
Wybranego zestawu nie ma na liście. Ponownie otwórz formularz.
Integracja już istnieje. Zestawy lampek wybierzesz w jej ustawieniach.
"""),
        "card": fields(CARD_KEYS, """
Lampki choinkowe
Wybierz encję światła (entity: light.…)
Brak połączenia. Ponawiam automatycznie.
Połącz ponownie
Łączę…
Ustawiam światło…
Chwila ciszy. Gotowe, kiedy zechcesz.
Spokojne, ciepłe światło
Włącz
Wyłącz
Jasność
Jasność w procentach
Zmiana jasności przełącza lampki na światło stałe.
Nastrój światła
Spokojne
Wybierz efekt świecenia
Tempo
Szybkość efektu
BLUETOOTH · LOKALNIE
Automatyzacje
Nie udało się zmienić ustawień. Spróbuj ponownie.
Nie otrzymano potwierdzenia jasności. Wyświetlam ostatnią znaną wartość.
Jasność, nastrój i tempo. Lokalne sterowanie lampkami Bluetooth.
"""),
        "dashboard": fields(DASHBOARD_KEYS, """
Lampki
Wieczór w dobrym świetle
Małe światła. Wielki klimat.
Wybierz nastrój dla każdego zestawu.
Na Twoich zasadach
Dodaj automatyzację z gotowego szablonu
Wybierz zestawy lampek
"""),
        "effects": dict(zip(EFFECT_KEYS.split(), ["Spokojne · regulacja jasności", "Kombinacja", "Falowe", "Sekwencyjne", "Powolne świecenie", "Błyskanie", "Powolne gaszenie", "Miganie", "Stałe"], strict=True)),
        "exceptions": {"control_failed": "Nie udało się sterować zestawem {name}: {error}", "unknown_effect": "Nieznany efekt świecenia: {effect}"},
        "blueprint": fields(BLUEPRINT_KEYS, """
Lampki · wieczorny harmonogram
Włącza i wyłącza wybrane zestawy o zadanych godzinach. Wybierz regulację jasności albo efekt. Wybranie efektu przełącza urządzenie w tryb efektów.
Lampki · jedna zmiana o wskazanej godzinie
Włącz, wyłącz, ustaw jasność lub wybierz efekt o wskazanej godzinie. Utwórz kilka automatyzacji na różne godziny i wybierz dla każdej jeden lub kilka zestawów.
Zestawy lampek
Godzina włączenia
Godzina wyłączenia
Nastrój
Jasność
Używana tylko w trybie jasności; przełącza na światło stałe.
Godzina zmiany
Co zrobić
Włącz
Wyłącz
Ustaw jasność
Wybierz efekt
Efekt
Używany dla akcji wyboru efektu.
"""),
    },
    "de": {
        "config": fields(CONFIG_KEYS, """
Lichterketten auswählen
Wähle eine oder mehrere Lichterketten aus. Schalte neue Lichterketten ein und schließe die Handy-App, damit sie gefunden werden. Das Dashboard wird automatisch erstellt; eigene Ansichten kannst du daneben hinzufügen.
Lichterketten
Dashboard mit eigenen Steuerkarten erstellen
Name des Dashboards
Wähle mindestens eine Lichterkette aus.
Keine Lichterketten gefunden. Prüfe Bluetooth, schalte die Lichterketten ein und öffne dieses Formular erneut.
Die ausgewählte Lichterkette ist nicht mehr aufgelistet. Öffne das Formular erneut.
Bereits eingerichtet. Wähle die Lichterketten in den Integrationsoptionen aus.
"""),
        "card": fields(CARD_KEYS, """
Lichterkette
Wähle eine Licht-Entität aus (entity: light.…)
Nicht verbunden. Automatischer Neuversuch.
Erneut verbinden
Verbindung wird hergestellt…
Licht wird eingestellt…
Ein ruhiger Moment. Bereit, wenn du es bist.
Sanftes, gleichmäßiges Licht
Einschalten
Ausschalten
Helligkeit
Helligkeit in Prozent
Eine Helligkeitsänderung schaltet auf gleichmäßiges Licht um.
Lichtstimmung
Ruhig
Lichteffekt auswählen
Tempo
Effektgeschwindigkeit
BLUETOOTH · LOKAL
Automationen
Die Einstellungen konnten nicht geändert werden. Bitte erneut versuchen.
Die Helligkeit wurde nicht bestätigt. Der letzte bekannte Wert wird angezeigt.
Helligkeit, Stimmung und Tempo. Lokale Bluetooth-Steuerung für Lichterketten.
"""),
        "dashboard": fields(DASHBOARD_KEYS, """
Lichterketten
Ein Abend im richtigen Licht
Kleine Lichter. Große Stimmung.
Wähle für jede Lichterkette eine Stimmung.
Dein Licht, deine Regeln
Automation aus einer Vorlage erstellen
Lichterketten auswählen
"""),
        "effects": dict(zip(EFFECT_KEYS.split(), ["Ruhiges Licht · Helligkeitsregelung", "Kombination", "Wellen", "Sequenziell", "Langsames Aufleuchten", "Lauflicht", "Langsames Ausblenden", "Funkeln", "Dauerlicht"], strict=True)),
        "exceptions": {"control_failed": "{name} konnte nicht gesteuert werden: {error}", "unknown_effect": "Unbekannter Lichteffekt: {effect}"},
        "blueprint": fields(BLUEPRINT_KEYS, """
Lichterketten · Abendzeitplan
Schaltet die ausgewählten Lichterketten zu den festgelegten Zeiten ein und aus. Wähle Helligkeitsregelung oder einen Lichteffekt. Ein Effekt schaltet das Gerät in den Effektmodus.
Lichterketten · Änderung zu einer Uhrzeit
Zu einer festgelegten Uhrzeit einschalten, ausschalten, die Helligkeit einstellen oder einen Effekt wählen. Erstelle mehrere Automationen für unterschiedliche Uhrzeiten und wähle jeweils eine oder mehrere Lichterketten.
Lichterketten
Einschaltzeit
Ausschaltzeit
Lichtstimmung
Helligkeit
Nur im Helligkeitsmodus verwendet; schaltet auf gleichmäßiges Licht um.
Zeitpunkt der Änderung
Aktion
Einschalten
Ausschalten
Helligkeit einstellen
Effekt auswählen
Lichteffekt
Wird für die Aktion zur Effektauswahl verwendet.
"""),
    },
    "es": {
        "config": fields(CONFIG_KEYS, """
Elige tus luces
Selecciona uno o varios conjuntos de luces. Para descubrir conjuntos nuevos, enciéndelos y cierra la aplicación del móvil. El panel se genera automáticamente; puedes añadir tus propias vistas junto a él.
Conjuntos de luces
Crear un panel con tarjetas de control personalizadas
Nombre del panel
Selecciona al menos un conjunto de luces.
No se encontraron luces. Comprueba el Bluetooth, enciende las luces y vuelve a abrir este formulario.
El conjunto seleccionado ya no aparece en la lista. Vuelve a abrir el formulario.
La integración ya está configurada. Elige los conjuntos de luces en sus opciones.
"""),
        "card": fields(CARD_KEYS, """
Luces navideñas
Elige una entidad de luz (entity: light.…)
Sin conexión. Reintentando automáticamente.
Reintentar conexión
Conectando…
Ajustando las luces…
Un momento de calma. Listas cuando quieras.
Luz suave y constante
Encender
Apagar
Brillo
Brillo en porcentaje
Al cambiar el brillo, las luces pasan a luz constante.
Ambiente de luz
Calma
Elegir un efecto de iluminación
Ritmo
Velocidad del efecto
BLUETOOTH · LOCAL
Automatizaciones
No se pudieron cambiar los ajustes. Inténtalo de nuevo.
No se confirmó el brillo. Se muestra el último valor conocido.
Brillo, ambiente y ritmo. Control local de luces por Bluetooth.
"""),
        "dashboard": fields(DASHBOARD_KEYS, """
Luces
Una noche con la luz perfecta
Pequeñas luces. Un gran ambiente.
Elige un ambiente para cada conjunto de luces.
Tus luces, tus reglas
Crear una automatización a partir de una plantilla
Elegir conjuntos de luces
"""),
        "effects": dict(zip(EFFECT_KEYS.split(), ["Luz tranquila · control de brillo", "Combinación", "Ondas", "Secuencial", "Iluminación gradual", "Luces en movimiento", "Desvanecimiento lento", "Destellos", "Luz fija"], strict=True)),
        "exceptions": {"control_failed": "No se pudo controlar {name}: {error}", "unknown_effect": "Efecto de iluminación desconocido: {effect}"},
        "blueprint": fields(BLUEPRINT_KEYS, """
Luces · horario nocturno
Enciende y apaga los conjuntos seleccionados a las horas elegidas. Selecciona el control de brillo o un efecto de iluminación. Un efecto cambia el dispositivo al modo de efectos.
Luces · un cambio a una hora concreta
Enciende, apaga, ajusta el brillo o selecciona un efecto a una hora concreta. Crea varias automatizaciones para distintas horas y elige uno o varios conjuntos para cada una.
Conjuntos de luces
Hora de encendido
Hora de apagado
Ambiente de luz
Brillo
Solo se utiliza en el modo de brillo; cambia las luces a luz constante.
Hora del cambio
Acción
Encender
Apagar
Ajustar el brillo
Elegir un efecto
Efecto de iluminación
Se utiliza para la acción de elegir un efecto.
"""),
    },
}
