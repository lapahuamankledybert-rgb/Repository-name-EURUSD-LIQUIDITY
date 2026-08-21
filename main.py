# ============================================================
# EURUSDm LIQUIDITY BACKTEST
# Estrategia basada en Liquidez + Barrido + Confirmación
# ============================================================

from datos import conectar_mt5, descargar_datos
from backtest import ejecutar_backtest, mostrar_resultados


def main():

    print("=" * 60)
    print("        EURUSDm - LIQUIDITY BACKTEST")
    print("=" * 60)

    # --------------------------------------------------------
    # 1. CONECTAR A MT5
    # --------------------------------------------------------

    if not conectar_mt5():

        print("\nNo se pudo conectar con MetaTrader 5.")
        print("Verifica que MT5 esté abierto.")
        return

    # --------------------------------------------------------
    # 2. DESCARGAR DATOS
    # --------------------------------------------------------

    datos = descargar_datos()

    if datos is None:

        print("\nNo se pudieron obtener los datos.")
        return

    # --------------------------------------------------------
    # 3. EJECUTAR BACKTEST
    # --------------------------------------------------------

    print("\nIniciando backtest...")

    resultados = ejecutar_backtest(datos)

    # --------------------------------------------------------
    # 4. MOSTRAR RESULTADOS
    # --------------------------------------------------------

    mostrar_resultados(resultados)

    print("\nProceso terminado.")


# ============================================================
# EJECUCIÓN
# ============================================================

if __name__ == "__main__":

    main()
    