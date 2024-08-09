# sila2-cytomat

## Requirements

Based on open-cytomat

pip install open-cytomat


## Debugging
### RS232 Communication

To test communication install Serial Monitor like Termite
Settings:

<table>
  <tr>Port COM$$</tr>
  <tr>Baud Rate: 9600</tr>
Data Bits: 8<br>
Stop Bits: 1<br>
Parity : none<br>
Flow Control: None<br>
</table>
Transmitted Text: Append CR

Then test by sending ch:bs to get current status
