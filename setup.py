from setuptools import setup, find_packages

with open("README.md", encoding="utf-8") as f:
    long_description = f.read()

setup(
    name="commitloom",
    version="1.0.0",
    author="Lethe044",
    description="AI-powered commit message generator using Claude",
    long_description=long_description,
    long_description_content_type="text/markdown",
    url="https://github.com/Lethe044/commitloom",
    packages=find_packages(exclude=["tests*", "examples*"]),
    python_requires=">=3.9",
    install_requires=[
        "anthropic>=0.25.0",
    ],
    entry_points={
        "console_scripts": [
            "commitloom=commitloom.cli:main",
        ],
    },
    classifiers=[
        "Programming Language :: Python :: 3",
        "License :: OSI Approved :: MIT License",
        "Operating System :: OS Independent",
        "Topic :: Software Development :: Version Control :: Git",
        "Intended Audience :: Developers",
    ],
    keywords="git commit conventional-commits ai llm anthropic claude developer-tools",
)
