# Inventario de productos · Pruebas automatizadas

Actividad individual de Selenium WebDriver en Python. La aplicación base es el [inventario de Git Flow](https://github.com/HanselElmaduro/inventario-git-flow/tree/b9c01f6ba69c72a4e3da674932def0fad5715503). Esta versión añade una sesión de demostración al inventario. El CRUD conserva los productos en el navegador con `localStorage`.

## Preparación

Se necesita Python 3.12 y Google Chrome. Selenium Manager selecciona el controlador correspondiente en la primera ejecución. En un entorno con un controlador ya instalado, se puede indicar su ruta absoluta con `CHROMEDRIVER`. `CHROME_BINARY` permite indicar otra instalación de Chrome.

```sh
python -m venv .venv
```

Activa el entorno con `.venv\Scripts\Activate.ps1` en PowerShell o con `source .venv/bin/activate` en Linux y macOS. Luego instala las dependencias.

```sh
python -m pip install -r requirements.txt
```

## Ejecutar la aplicación

Elige una contraseña local de 8 a 64 caracteres. En PowerShell:

```powershell
$env:INVENTARIO_DEMO_PASSWORD = Read-Host "Contraseña de demostración"
python -m flask --app inventario run
```

En Bash:

```bash
read -rs -p "Contraseña de demostración: " INVENTARIO_DEMO_PASSWORD
printf '\n'
export INVENTARIO_DEMO_PASSWORD
python -m flask --app inventario run
```

Abre http://127.0.0.1:5000. Inicia sesión como `operador` con la contraseña que acabas de elegir. Al cerrar sesión, la vista vuelve al formulario de acceso.

## Ejecutar las pruebas

Desde la raíz del proyecto y con el entorno activado:

```sh
python -m pytest -v
```

La suite genera su propia contraseña temporal, inicia la aplicación en un puerto local disponible y crea un navegador con un perfil nuevo para cada escenario. Para ver la ejecución en pantalla:

```sh
python -m pytest -v --visible --pausa-demo=0.25
```

| Historia | Flujo | Camino feliz | Prueba negativa | Prueba de límites |
| --- | --- | --- | --- | --- |
| HU01 | Iniciar sesión | Acceso y sesión al recargar | Contraseña incorrecta | Longitudes de 7 y 8 caracteres |
| HU02 | Registrar producto | Registro y persistencia | Código duplicado | Cantidad 1 000 000 y 1 000 001 |
| HU03 | Consultar productos | Búsqueda insensible a mayúsculas y tildes | Sin coincidencias | Consulta con solo espacios |
| HU04 | Actualizar producto | Edición y persistencia | Código de otro producto | Cantidades de −1 y 0 |
| HU05 | Eliminar producto | Confirmación y persistencia | Cancelar en el diálogo | Eliminar el último producto |

## Evidencias

- [Reporte HTML de ejecución](evidencias/reporte.html). Descárgalo y ábrelo en un navegador para consultar los resultados y ampliar las capturas.
- [Capturas por escenario](evidencias/capturas). Cada imagen corresponde al estado del navegador al terminar una prueba.
- [Código de las pruebas](tests/test_inventario.py) y [configuración de ejecución y capturas](tests/conftest.py).
