# Windows candidate follow-up

Baseline 952268f4bd1fd46d6483d4b80a19c06d5905aaff included the Windows receiver deployment and shutdown changes.

## Targeted checks

- On Windows, build Vanilla 1.21.11 repeatedly with fresh asset directories. Prepare Fabric Loader 0.20.1 with Minecraft 1.21.11 under a folder named Playden Test. Check folder selection and cancellation preserve the window state.
- Use a healthy spare drive for verified USB export. Check the transition from hashing to drive setup, cancel during setup, then retry in the same process. Confirm a complete verified copy before safe ejection. The reported disappearance and Windows repair prompt do not establish the cause. Windows may defer cancellation while a driver handles an I/O request. Wait for worker completion.
- Remaining PS5 checks are USB0 and cancellation. Keep prior successful gameplay results.

## Compatibility investigations

Ownership is unresolved for both reports. Keep runtime settings unchanged pending evidence.

- Fabric 1.21.11 hangs on Saving world under Playden 0.14.0-beta.9, kit 0.51. Region files remain empty. Vanilla did not show the hang. Compare logs and a thread dump at save with a clean Fabric profile, check write errors and game directory arguments, and compare the same profile on desktop before assigning to packaging, Fabric, Minecraft or Playden.
- Keyboard text does not reach Minecraft menus. Compare physical keyboard input with Remote Play connected and disconnected, checking whether other Playden apps receive text and whether Minecraft sees key events versus character events. Establish input ownership before changing launcher arguments or controller mappings.
