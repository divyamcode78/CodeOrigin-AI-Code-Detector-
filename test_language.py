import unittest
from app.language import detect

class LanguageTests(unittest.TestCase):
    def test_snippets(self):
        for name,code in [('Python','def f(x):\n    return x'),('C++','#include <iostream>'),('C','#include <stdio.h>'),('Java','System.out.println(42);'),('C#','Console.WriteLine(42);'),('JavaScript','console.log(42);'),('TypeScript','const x: number = 4;'),('Ruby','puts "hi"'),('Go','package main\nfunc main() {}'),('Rust','fn main() {}'),('PHP','<?php echo 42;'),('SQL','SELECT id FROM users'),('Bash','#!/bin/bash\necho hi'),('Swift','import Foundation'),('Kotlin','fun main() {}'),('HTML','<html></html>'),('CSS','.title { color: red; }'),('Unknown','x = 1'),('Unknown','')]:
            with self.subTest(name=name):
                self.assertEqual(detect(code),name)
    def test_review_and_files(self):
        self.assertEqual(detect('x = 1','file.py'),'Python')
        self.assertEqual(detect('x = 1',review={'language':'Python'}),'Unknown')
        self.assertEqual(detect('let square x = x * x\nlet y = square 2',review={'language':'F#'}),'F#')
        self.assertEqual(detect('x = 1',review={'language':'<script>'}),'Unknown')
