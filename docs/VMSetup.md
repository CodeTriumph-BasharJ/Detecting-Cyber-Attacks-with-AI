# VM Installation & Setup Guide

> Get the SENG 499 Virtual Machine (VM) up and running on your device.

---

## 1. Install Cisco Secure Client

1. Go to the [UVic VPN portal](https://vpn.uvic.ca/+CSCOE+/logon.html#form_title_text)
2. Select the **Student VPN** group
3. Sign in with your **Netlink ID** and password
4. Click **Download**
5. Expand the + Instructions section below the download button for step-by-step instructions

> **Windows:** The VPN is typically ready to use immediately after installation.

> **Mac:** You may need to allow the Cisco Secure Client system extension. If you see an **Attention Required / System Extension Blocked** popup, click **Open Preferences** and follow the on-screen steps.

## 2. Connect to UVic VPN

### Windows / Mac

1. Launch **Cisco Secure Client**
2. Find `vpn.uvic.ca` in the box. If not found, type it in manually
3. Click **Connect**
4. In the new window, select the **Student VPN** group, sign in with your Netlink ID and passphrase, and complete authentication

### Linux

Linux is not currently supported.

### Troubleshooting

Click the **?** icon within Cisco Secure Client for common troubleshooting steps.

## 3. Access the SENG 499 VM

Once connected to VPN (or you are on a on-campus lab machine):

**1. Connect to the main server:**

```bash
ssh <yournetlinkid>@seng499.seng.uvic.ca
```

**2. Connect to our group VM (group 2):**

```bash
ssh seng499-group2
```
