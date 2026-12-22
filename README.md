# HyperShock

**How much sooner does methane mixed with air ignite after a short plasma pulse?** HyperShock estimates the time until ignition twice, once with a 10-nanosecond pulse and once without it. You can change the gas pressure, temperature, fuel mixture or electric field and see how the comparison changes.

## Start on your computer

### Windows 10 or 11 · 64-bit Intel or AMD

1. Save **HyperShock-Windows-x64.zip**.
2. In File Explorer, right-click the ZIP and choose **Extract All**.
3. Open the extracted folder and double-click **HyperShock.exe**.

The app opens a complete example. The Windows package includes Python, the simulation engine and plots. You can use it offline, without running setup commands. Keep the folder together. To remove it, close the app and delete the folder after saving any results you want to keep.

This build is unsigned. If your computer blocks it, follow your organization’s security policy. You can try the example below without running an executable.

### Try the example without installing software

Open **HyperShock.html** in a browser. The example uses the same built-in results table as the desktop. You can compare inputs and view a graph. The full desktop also runs the Cantera solver, exports data and includes a separate replay of simulated signals.

## Read the first result

Look at **Delay**. A smaller number means the gas ignited sooner. The model counts ignition when the gas temperature has risen by 400 kelvin.

| Starting temperature | Pulse on | Pulse off | Difference |
| --- | ---: | ---: | ---: |
| 1450 K, opening example | 1,038 µs | 1,098 µs | 60 µs earlier |
| 1500 K | 620 µs | 652 µs | 32 µs earlier |

**Try it.** Change only **Temperature** to **1500** and press **Run**. In the browser, choose **Try 1500 K**. In this example, hotter gas ignites sooner in both cases. The pulse makes a smaller difference at the higher temperature. One microsecond (µs) is a millionth of a second.

**Run** looks up and interpolates earlier simulations. **Solve** runs the chemistry calculation directly in Cantera. Both use the same simplified assumptions. The **O**, **H** and **OH** rows show the amounts of reactive gas species at ignition.

HyperShock is a research prototype. These values come from simulations with no experimental validation. The replay uses synthetic signals. The app has no connection to hardware and should never guide equipment controls or safety decisions.

## Explore further

- **Help → Getting started** explains the controls inside the app.
- Open **hs.cmd** to use the terminal instead. Type `?` to see commands.
- Read the [user guide](docs/Guide.md) for plots, parameter sweeps, scripting and model assumptions.

<details>
<summary>Running from source on Windows, macOS or Linux</summary>

A source ZIP from GitHub contains the code. Use the portable Windows ZIP above for the bundled runtime.

To run the source, install [Python 3.12](https://www.python.org/downloads/) with Tk and venv. Extract the entire project and open **HyperShock.cmd** on Windows or **HyperShock.command** on macOS. On Linux run `sh HyperShock.command`. If macOS did not preserve execute permissions, run `sh HyperShock.command` in the project folder.

On the first launch the setup explains which packages are needed. Enter **y** to download them into the project’s own `.venv` folder. Later launches work offline. If you prefer to skip setup, open **HyperShock.html**.

For terminal use after setup, run `.\hs.cmd` on Windows or `./hs` on macOS and Linux. See [developer instructions](docs/Guide.md#development-and-reproducibility) and [Windows packaging](tools/windows/README.md).

</details>
