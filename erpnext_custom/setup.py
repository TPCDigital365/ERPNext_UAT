from setuptools import setup, find_packages

with open("requirements.txt") as f:
    install_requires = f.read().strip().split("\n")

setup(
    name="erpnext_custom",
    version="0.1.0",
    description="Custom ERP extensions: Multi-company, BIPO HR, Labor Supply, ITSM with AI",
    author="Company",
    author_email="support@company.com",
    packages=find_packages(),
    zip_safe=False,
    include_package_data=True,
    install_requires=install_requires,
)
