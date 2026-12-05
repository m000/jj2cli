""" j2cli main file """
import importlib.metadata

__author__  = "Manolis Stamatogiannakis"
__email__   = "mstamat@gmail.com"
__version__ =  importlib.metadata.version('jj2cli')

from jj2cli.cli import render

# The entry point of the jj2 command (jj2cli:render) and of python -m jj2cli.
__all__ = ['render']
