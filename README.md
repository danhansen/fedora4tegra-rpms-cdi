# Tegra compute-only CDI

This optional RPM is for the shared R36 nvgpu stack on Xavier NX and AGX.
Install NVIDIA's nvidia-container-toolkit-base first. Build the RPM with
`rpmbuild -ba --define "_sourcedir $PWD" tegra-cdi.spec` on Fedora 45.
After installation, enable the vendor nvidia-cdi-refresh.service and
nvidia-cdi-refresh.path and restart nvidia-cdi-refresh.service. Check
`nvidia-ctk cdi list` before running Podman. Restart the service after
driver library updates. Neither Docker nor the desktop GPU driver is needed.

The installed CSV contains the fixed R36 inputs. The service adds the one
renderer owned by the Host1x DRM driver, stages the vendor output under
/run/tegra-cdi and verifies both device groups and library coverage
before publishing under /run/cdi. Missing inputs fail the service and
use its bounded retries. If loading finishes later, restart the service
after checking the journal and device ownership. A failed refresh removes
only its generated /run/cdi/nvidia-xavier.yaml. The service does not watch
every device or library change. Before switching to a static spec or
uninstalling, disable the automatic refresh and retire that generated
file. Existing containers retain their original device bindings.

The old static /etc/cdi/nvidia-xavier.yaml takes precedence. Back it up outside
CDI search directories before intentionally migrating to automatic discovery.
Do not use two definitions for nvidia.com/gpu=all. A reboot clears /run/cdi.

Use rootless crun with `--device nvidia.com/gpu=all --group-add keep-groups`
as a user with video device access. Supply the application CUDA runtime in
the image. The CSV imports the host driver, not CUDA development libraries.
