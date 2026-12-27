# calc-checkboxes · Casillas para Calc

Una extensión de LibreOffice que pone casillas de verificación en las celdas de Calc: las insertas desde el menú y las marcas con un clic, como en Google Sheets o Excel.

[English](README.md) · **Español**

![Una lista de la compra en Calc con una columna de casillas, algunas marcadas](docs/screenshot.png)

## Por qué

Se [pide desde 2020](https://bugs.documentfoundation.org/show_bug.cgi?id=133417) en el registro de errores de LibreOffice, y la gente sigue abriendo la misma petición; la última, en agosto de 2026. Quien la abrió contó trece pasos para tener una sola casilla que funcione con los controles de formulario que ya trae Calc.

En los foros hay una macro que lo hace con doble clic. El 27 de diciembre de 2026 no encontré ninguna extensión para esto, ni en la web de extensiones de LibreOffice ni en GitHub.

## Instalación

1. Descarga `calc-checkboxes.oxt` de la [última versión](https://github.com/moseteyt/calc-checkboxes/releases/latest).
2. Ábrelo con LibreOffice (o *Herramientas ▸ Extensiones ▸ Añadir*) y reinicia LibreOffice.

Necesita LibreOffice 7.0 o posterior. En Linux, si instalaste LibreOffice desde tu distribución, quizá necesites también su puente con Python: `python3-uno` en Debian y Ubuntu, `libreoffice-pyuno` en Fedora.

## Uso

- **Insertar:** selecciona las celdas y elige *Insertar ▸ Casilla*. Si seleccionas columnas enteras, las casillas llegan hasta la última fila con datos.
- **Marcar o desmarcar:** haz clic en la casilla o pulsa la barra espaciadora. Con varias seleccionadas, la barra las marca todas; si ya lo estaban, las desmarca.
- **Contar:** cada casilla es un 1 o un 0, así que sirven las fórmulas normales.

| Fórmula | Resultado |
|---|---|
| `=SUMA(B2:B20)` | cuántas hay marcadas |
| `=SUMA(B2:B20)/CONTAR(B2:B20)` | cuánto llevas hecho (dale formato de porcentaje) |
| `=SI(B2;"Hecho";"Pendiente")` | un texto según la casilla |

Para tachar lo que ya está hecho, usa *Formato ▸ Condicional ▸ Condición* con la fórmula `$B2=1` y un estilo con el texto tachado.

En *Insertar ▸ Opciones de las casillas* puedes convertirlas otra vez en VERDADERO y FALSO, y pedir doble clic en lugar de uno si marcas cosas sin querer.

## Conviene saber

- **El archivo no necesita macros ni la extensión.** Una casilla es un número con un formato que la dibuja. Quien abra el archivo sin esta extensión, en LibreOffice o en Excel, ve las casillas y puede cambiarlas escribiendo 1 o 0.
- **No pisa nada.** Las celdas con texto, fechas u otros números se quedan como están, y te dice cuántas son. Las celdas protegidas no cambian. Todo se deshace en un solo paso.
- El resultado de una fórmula también se puede ver como casilla. Al hacer clic en ella no pasa nada.

## Límites

- La casilla cambia al hacer clic en cualquier parte de la celda, no solo en el dibujo. Para seleccionar una celda sin cambiarla, usa las flechas, arrastra, o haz Ctrl + clic.
- En Excel las casillas se ven, pero no se pueden pulsar. Al revés, las casillas propias de Excel llegan a Calc como VERDADERO y FALSO: selecciónalas y usa *Insertar ▸ Casilla* para verlas como casillas.
- Las casillas son caracteres (☑ y ☐), así que su aspecto exacto depende de las letras de cada ordenador.
- No funciona en Collabora Online ni en las apps móviles, donde no se pueden instalar extensiones como esta.
- Un clic es un cambio: un archivo que abres solo para mirarlo puede acabar modificado. Si te preocupa, ábrelo como solo lectura.

## Privacidad

No se conecta a Internet ni guarda nada sobre tus archivos. Solo recuerda si prefieres un clic o dos.

## Desarrollo

```
python3 build.py                              # crea dist/calc-checkboxes.oxt
python3 -m unittest tests/test_core.py        # las reglas, sin LibreOffice
python3 -m unittest tests/test_office.py      # dentro de un LibreOffice de verdad, sin pantalla
python3 -m unittest tests/test_screen.py      # con ratón y teclado reales en una pantalla virtual (Linux)
```

Las dos últimas arrancan LibreOffice con un perfil propio, así que no tocan el tuyo. Define `SOFFICE` si no está en la ruta, y usa el Python que trae LibreOffice si el tuyo no tiene el módulo `uno`. GitHub las pasa en Linux, Windows y macOS.

## Licencia

[MIT](LICENSE)
