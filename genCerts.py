from ipaddress import IPv4Address, IPv6Address
from typing import Optional, Union, List
import uuid

# CONFIGURATION: Certificate content
SERVER_UUID = uuid.uuid4()
SERVER_IP_ADRESSES_AND_DNS_NAMES: List[Union[str, IPv4Address, IPv6Address]] = [
    "localhost",
    IPv4Address("127.0.0.1"),
]
ISSUER = dict(
    country_code="CH",  # Switzerland
    state_or_province="SG",  # Canton of St. Gallen
    locality="Rapperswil-Jona",
    organization="Association Consortium Standardization in Lab Automation (SiLA)",
    common_name="sila-standard.org",
)
SUBJECT = dict(
    country_code="CH",  # Switzerland
    state_or_province="SG",  # Canton of St. Gallen
    locality="Rapperswil-Jona",
    organization="Association Consortium Standardization in Lab Automation (SiLA)",
    common_name="SiLA2",  # required by SiLA specification
)
CA_KEY_PASSPHRASE: Optional[str] = None
SERVER_KEY_PASSPHRASE: Optional[str] = None

# CONFIGURATION: Output files
CA_CERT_FILE = "ca-cert.pem"
CA_KEY_FILE = "ca-key.pem"
SERVER_CERT_FILE = "server-cert.pem"
SERVER_KEY_FILE = "server-key.pem"
SERVER_UUID_FILE = "server-uuid.txt"

# EXECUTION (Do not modify this part)
from datetime import timedelta, datetime
import ipaddress
import os
from cryptography import x509
from cryptography.hazmat.primitives import serialization, hashes
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_private_key() -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(public_exponent=0x10001, key_size=2048)


def write_key(key: rsa.RSAPrivateKey, out_pem_file: str, passphrase: Optional[str] = None) -> None:
    encryption_method: serialization.KeySerializationEncryption
    if passphrase is not None:
        encryption_method = serialization.BestAvailableEncryption(passphrase.encode("UTF-8"))
    else:
        encryption_method = serialization.NoEncryption()

    with open(out_pem_file, "wb") as fp:
        fp.write(
            key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=encryption_method,
            )
        )


def write_cert(cert: x509.Certificate, out_pem_file: str) -> None:
    with open(out_pem_file, "wb") as fp:
        fp.write(cert.public_bytes(serialization.Encoding.PEM))


def generate_ca_cert(
        subject: x509.Name,
        key: rsa.RSAPrivateKey,
        issuer: Optional[x509.Name] = None,
        duration: timedelta = timedelta(days=3650),
) -> x509.Certificate:
    return (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer if issuer is not None else subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.utcnow())
        .not_valid_after(datetime.utcnow() + duration)
        .add_extension(x509.SubjectKeyIdentifier.from_public_key(key.public_key()), critical=False)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(key.public_key()), critical=False)
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .sign(key, hashes.SHA256())
    )


def generate_server_cert(
        server_name: x509.Name,
        server_key: rsa.RSAPrivateKey,
        server_uuid: uuid.UUID,
        ca_name: x509.Name,
        ca_key: rsa.RSAPrivateKey,
        subject_alternative_name: x509.SubjectAlternativeName,
        duration: timedelta = timedelta(days=3650),
):
    return (
        x509.CertificateBuilder()
        .subject_name(server_name)
        .issuer_name(ca_name)
        .public_key(server_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.utcnow())
        .not_valid_after(datetime.utcnow() + duration)
        .add_extension(x509.AuthorityKeyIdentifier.from_issuer_public_key(ca_key.public_key()), critical=False)
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=False)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,
                key_encipherment=True,
                data_encipherment=True,
                key_cert_sign=False,
                key_agreement=False,
                crl_sign=False,
                decipher_only=False,
                encipher_only=False,
            ),
            critical=False,
        )
        .add_extension(subject_alternative_name, critical=False)
        .add_extension(
            x509.UnrecognizedExtension(x509.ObjectIdentifier("1.3.6.1.4.1.58583"), str(server_uuid).encode("ascii")),
            critical=False,
        )
        .sign(ca_key, hashes.SHA256())
    )


def build_subject_alternative_name(*addresses: Union[str, IPv4Address, IPv6Address]) -> x509.SubjectAlternativeName:
    targets = []
    for address in addresses:
        if isinstance(address, (IPv4Address, IPv6Address)):
            targets.append(x509.IPAddress(address))
        else:
            try:
                address = ipaddress.ip_address(address)
                targets.append(x509.IPAddress(address))
            except ValueError:
                targets.append(x509.DNSName(address))
    return x509.SubjectAlternativeName(targets)


def get_x509_name(
        *, country_code: str, state_or_province: str, locality: str, organization: str, common_name: str
) -> x509.Name:
    return x509.Name(
        [
            x509.NameAttribute(x509.NameOID.COUNTRY_NAME, country_code),
            x509.NameAttribute(x509.NameOID.STATE_OR_PROVINCE_NAME, state_or_province),
            x509.NameAttribute(x509.NameOID.LOCALITY_NAME, locality),
            x509.NameAttribute(x509.NameOID.ORGANIZATION_NAME, organization),
            x509.NameAttribute(x509.NameOID.COMMON_NAME, common_name),
        ]
    )


def main():
    # generate CA key and cert
    ca_key = generate_private_key()
    ca_cert = generate_ca_cert(subject=get_x509_name(**ISSUER), key=ca_key)

    # server setup
    server_name = get_x509_name(**SUBJECT)
    server_san = build_subject_alternative_name(*SERVER_IP_ADRESSES_AND_DNS_NAMES)
    server_uuid = uuid.uuid4()

    # generate server key and cert
    server_key = generate_private_key()
    server_cert = generate_server_cert(
        server_name=server_name,
        server_key=server_key,
        server_uuid=server_uuid,
        ca_name=ca_cert.subject,
        ca_key=ca_key,
        subject_alternative_name=server_san,
    )

    # write files
    with open(SERVER_UUID_FILE, "w") as uuid_fp:
        uuid_fp.write(str(server_uuid) + os.linesep)
    write_key(ca_key, CA_KEY_FILE, CA_KEY_PASSPHRASE)
    write_cert(ca_cert, CA_CERT_FILE)
    write_key(server_key, SERVER_KEY_FILE, SERVER_KEY_PASSPHRASE)
    write_cert(server_cert, SERVER_CERT_FILE)


if __name__ == '__main__':
    main()

