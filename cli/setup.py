from setuptools import setup

setup(name='cliApplication',
      version='1.0',
      py_modules=['cliapp'],
      install_requires=["Click"],
      entry_points='''
      [console_scripts]
      hello=cliapp:cli''')
