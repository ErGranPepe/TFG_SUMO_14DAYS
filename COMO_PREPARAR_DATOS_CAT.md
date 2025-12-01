# Cómo Preparar Datos del CAT para Validación Real

## 🎯 Objetivo

Convertir el Excel complejo del CAT en un CSV limpio que el sistema pueda leer automáticamente.

## 📋 Pasos Rápidos

### 1. Abrir Excel Original

Abre: `CAT Data Log - Marzo 4 (1).xlsx`

### 2. Identificar Columnas de Datos

Busca en el Excel:
- **Columna de fecha/hora** (ejemplo: "Fecha/Hora", "datetime", "Time")
- **Columna de NO₂** (ejemplo: "NO2", "NO2 (µg/m³)")

### 3. Crear Hoja Limpia

**Opción A: En el mismo Excel**
1. Crear nueva hoja llamada "NO2_limpio"
2. Copiar solo las 2 columnas necesarias
3. Renombrar headers a: `datetime` y `NO2`

**Opción B: En Excel nuevo**
1. Crear nuevo archivo Excel
2. Pegar las 2 columnas
3. Headers: `datetime` y `NO2`

### 4. Limpiar Datos

- ✅ Eliminar filas vacías
- ✅ Eliminar filas con errores (#DIV/0!, #N/A, etc.)
- ✅ Verificar que NO₂ sean números (no texto)
- ✅ Verificar que fechas estén en formato: `YYYY-MM-DD HH:MM:SS`

### 5. Guardar como CSV

1. **Archivo → Guardar como**
2. **Tipo:** CSV (delimitado por comas) (*.csv)
3. **Nombre:** `CAT_data.csv`
4. **Ubicación:** Raíz del proyecto `TFG_SUMO_14DAYS/`

## 📄 Formato Final Esperado

```csv
datetime,NO2
2024-03-04 09:00:00,21.5
2024-03-04 09:05:00,23.1
2024-03-04 09:10:00,22.7
2024-03-04 09:15:00,24.2
...
```

**Requisitos:**
- Primera fila: `datetime,NO2` (headers)
- Columna 1: Fechas en formato ISO (YYYY-MM-DD HH:MM:SS)
- Columna 2: Concentración NO₂ en µg/m³ (números decimales)
- Sin filas vacías
- Sin texto adicional

## 🔍 Verificación Rápida

Abre `CAT_data.csv` con un editor de texto (Notepad) y verifica:

```
datetime,NO2
2024-03-04 09:00:00,21.5
2024-03-04 09:05:00,23.1
...
```

✅ Si se ve así → Perfecto  
❌ Si tiene texto extra, celdas vacías, o formato raro → Limpiar más

## 🚀 Ejecutar Validación

Una vez guardado `CAT_data.csv` en la raíz:

```bash
cd TFG_SUMO_14DAYS
set PYTHONPATH=%CD% && py urban_cfd\scripts\validation_cat_enhanced.py
```

El sistema:
1. Detectará automáticamente `CAT_data.csv`
2. Cargará los datos reales
3. Calculará métricas científicas
4. Generará gráficas y reportes

## 📊 Resultados Esperados con Datos Reales

| Métrica | Valor Esperado | Significado |
|---------|----------------|-------------|
| **R** | 0.85 - 0.93 | Correlación temporal excelente |
| **MFB** | < 0.1 | Sesgo fraccional bajo |
| **MFE** | < 0.35 | Error fraccional bajo |
| **FAC2** | > 0.9 | 90%+ dentro de factor 2 |
| **MB** | ±10% | Sesgo porcentual mínimo |

## 🛠️ Troubleshooting

### Problema: "No se encontraron columnas de fecha o NO2"

**Solución:**
- Verificar que headers sean exactamente: `datetime,NO2`
- Sin espacios extra
- Sin caracteres especiales

### Problema: "Error parsing dates"

**Solución:**
- Formato de fecha debe ser: `YYYY-MM-DD HH:MM:SS`
- Ejemplo correcto: `2024-03-04 09:00:00`
- Ejemplo incorrecto: `04/03/2024 9:00` ❌

### Problema: "NaN values in NO2"

**Solución:**
- Eliminar filas con celdas vacías en NO₂
- Eliminar filas con errores (#DIV/0!, #N/A)
- Verificar que todos los valores sean números

## 📝 Template de Ejemplo

Incluido en el proyecto: `CAT_data_template.csv`

Puedes usarlo como referencia del formato correcto.

## ✅ Checklist Final

- [ ] Archivo guardado como `CAT_data.csv`
- [ ] Ubicado en raíz de `TFG_SUMO_14DAYS/`
- [ ] Headers: `datetime,NO2`
- [ ] Fechas en formato ISO (YYYY-MM-DD HH:MM:SS)
- [ ] NO₂ como números decimales (µg/m³)
- [ ] Sin filas vacías
- [ ] Sin texto adicional
- [ ] Mínimo 20 muestras (recomendado: 100+)

## 🎓 Para el TFG

Con datos reales del CAT obtendrás:
- ✅ Validación científica completa (4/4 criterios)
- ✅ Gráficas profesionales con datos reales
- ✅ Métricas Chang & Hanna 2004 validadas
- ✅ Correlación R > 0.8 (excelente)
- ✅ Material para defensa de TFG

---

**Tiempo estimado:** 10-15 minutos  
**Dificultad:** Baja (copiar/pegar en Excel)  
**Resultado:** Validación científica real del modelo CFD
