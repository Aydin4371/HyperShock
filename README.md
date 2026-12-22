# HyperShock

HyperShock estimates how long a methane–air mixture takes to ignite with and without a 10-nanosecond plasma pulse. Change the temperature, pressure, fuel mixture or electric field to see how the two ignition times change.

## [Download HyperShock for Windows (64-bit ZIP, 51 MB)](https://github.com/Aydin4371/HyperShock/releases/download/v0.3.1/HyperShock-Windows-x64.zip)

**Windows 10 or 11 · Intel or AMD · Runs offline**

The ZIP includes Python, the Cantera solver and plotting tools. No installation or setup commands are required.

1. Click the Windows download above and save **HyperShock-Windows-x64.zip**.
2. In File Explorer, right-click the ZIP, choose **Extract All**, then click **Extract**.
3. Open the extracted **HyperShock** folder and double-click **HyperShock.exe**. If Windows hides file extensions, choose **HyperShock** with type **Application**. Keep the folder together.

**A sample case opens automatically.** Look at **Delay** on the left. The example predicts ignition about **60 microseconds earlier** with the pulse. Change **Temperature** from **1450** to **1500** and click **Run** to compare.

The app is unsigned. If Windows blocks it, follow your computer’s security policy and try the browser demo below.

### [Download the offline browser demo](https://github.com/Aydin4371/HyperShock/releases/download/v0.3.1/HyperShock.html)

Save **HyperShock.html**, open it in your browser and select **Try 1500 K**. The demo uses the same results table as the desktop app. The full desktop also runs the solver directly, exports data and replays simulated signals.

![HyperShock desktop showing ignition times with the pulse on and off, plots and the command line](docs/desktop.png)

## Read the first result

The model counts ignition when the gas temperature has risen by 400 kelvin. **Delay** is the time it takes to reach that point. One microsecond (µs) is a millionth of a second.

| Starting temperature | Pulse on | Pulse off | Difference |
| --- | ---: | ---: | ---: |
| 1450 K, opening example | 1,038 µs | 1,098 µs | 60 µs earlier |
| 1500 K | 620 µs | 652 µs | 32 µs earlier |

In this example, hotter gas ignites sooner in both cases. The pulse makes a smaller difference at the higher temperature.

**Run** looks up and interpolates earlier simulations. **Solve** runs the chemistry calculation directly in Cantera. Both use the same simplified assumptions. The **O**, **H** and **OH** rows show the amounts of reactive gas species at ignition.

HyperShock is a research prototype. These values come from simulations with no experimental validation. The replay uses synthetic signals. The app has no connection to hardware and should never guide equipment controls or safety decisions.

## Explore further

- **Help → Getting started** explains the controls inside the app.
- Open **hs.cmd** to use the terminal instead. Type `?` to see commands.
- Read the [user guide](docs/Guide.md) for plots, parameter sweeps, scripting and model assumptions.
- The desktop, solver and exports passed an automated check on Windows Server 2025. See the [v0.3.1 release notes and file checksums](https://github.com/Aydin4371/HyperShock/releases/tag/v0.3.1).

<details>
<summary>Running from source on Windows, macOS or Linux</summary>

A source ZIP from GitHub contains the code. Use the portable Windows ZIP above for the bundled runtime.

To run the source, install [Python 3.12](https://www.python.org/downloads/) with Tk and venv. Extract the entire project and open **HyperShock.cmd** on Windows or **HyperShock.command** on macOS. On Linux run `sh HyperShock.command`. If macOS did not preserve execute permissions, run `sh HyperShock.command` in the project folder.

On the first launch the setup explains which packages are needed. Enter **y** to download them into the project’s own `.venv` folder. Later launches work offline. If you prefer to skip setup, open **HyperShock.html**.

For terminal use after setup, run `.\hs.cmd` on Windows or `./hs` on macOS and Linux. See [developer instructions](docs/Guide.md#development-and-reproducibility) and [Windows packaging](tools/windows/README.md).

</details>
